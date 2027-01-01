"""The mail that carries an offer to the customer (docs/07 §5).

A person asks for it, and only then the system sends it, once the file of the version is kept.
"""

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import cast
from uuid import UUID

from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from apps.customers.application.work import email_of, named_customers
from apps.offers.application.content import may_sign, text_of
from apps.offers.application.errors import (
    MailAddressError,
    MailEmptyError,
    MailLostError,
    MailNotWaitingError,
    MailOffError,
    MailUnavailableError,
    OfferReplacedError,
    TooManyMailsError,
)
from apps.offers.application.links import (
    address_of,
    has_newer,
    require_open_link,
    require_ready_for_link,
)
from apps.offers.application.page import CustomerPage, page_for_staff
from apps.offers.application.ports import Letter, Mailer
from apps.offers.application.printout import in_words
from apps.offers.application.rules import LONGEST_MAIL, MAIL_TEXTS, company
from apps.offers.application.writing import require_in_force
from apps.offers.domain.content import Block
from apps.offers.domain.mailing import WhyNotMailed
from apps.offers.models import Offer, OfferMail, OfferPdf, OfferVersion
from apps.offers.permissions import MODULE, OFFERS_SEND
from config.container import file_storage, mailer
from core.auth.models import StaffUser
from core.calendar.business_calendar import company_day
from core.domain.errors import DomainError
from core.domain.lines import BusinessLine
from core.locks import lock_name
from core.modules.application.queries import is_on
from core.permissions.application.access import has_permission, require_permission
from core.permissions.application.records import RecordDeniedError, get_visible
from core.settings.application.queries import current

LONGEST_SUBJECT = 200
_WORD = re.compile(r"\S+")
# However somebody writes the domain.
_LINK = re.compile(r"/oferta/[\w-]{43}", re.ASCII | re.IGNORECASE)
# Far more than anybody sends by hand. why: with a stolen session somebody could write to the whole
# world from the mailbox of the company.
MOST_MAILS = {timedelta(hours=1): 20, timedelta(days=1): 60}


@dataclass(frozen=True, slots=True, kw_only=True)
class MailData:
    to: str = field(repr=False)
    subject: str = field(repr=False)
    text: str = field(repr=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class MailDraft(MailData):
    # False: the person copies the text to their own mailbox.
    may_send: bool
    earlier: list[OfferMail] = field(repr=False)


def mail_draft(user: StaffUser, offer_id: UUID, number: int) -> MailDraft:
    """What to start from. Names nobody whom this person may not see."""
    require_permission(user, OFFERS_SEND)
    offer = get_visible(user, Offer.objects.all(), offer_id)
    version = offer.versions.select_related("offer", "issuer").filter(number=number).first()
    if version is None:
        raise RecordDeniedError
    page = page_for_staff(user, version)
    customer_id = version.customer_id if version.sent_at else offer.customer_id
    return MailDraft(
        to=email_of(user, customer_id) if customer_id else "",
        subject=f"Oferta {page.number}",
        text=_filled(current(MAIL_TEXTS[BusinessLine(offer.line)]), page),
        may_send=mailer() is not None,
        earlier=_earlier(user, version, customer_id),
    )


def _earlier(user: StaffUser, version: OfferVersion, customer_id: UUID | None) -> list[OfferMail]:
    """An address belongs to the card. Who does not see the card sees only what they have typed."""
    mails = version.mails.select_related("asked_by")
    if customer_id and customer_id in named_customers(user, {customer_id}):
        return [*mails]
    return [*mails.filter(asked_by=user)] if customer_id is None else []


def require_worth_mailing(version: OfferVersion, now: datetime) -> None:
    """Asked at the click and again just before the mail leaves: hours may pass between them."""
    require_ready_for_link(version)
    require_in_force(version, company_day(now))
    require_open_link(version)
    if has_newer(version):
        raise OfferReplacedError


def keep_mail(version: OfferVersion, mail: MailData, person: StaffUser, now: datetime) -> OfferMail:
    if mailer() is None:
        raise MailOffError
    to = mail.to.strip()
    try:
        validate_email(to)
    except ValidationError:
        raise MailAddressError from None
    # One line, whatever somebody pastes: a second one could pretend to be a header.
    subject = _without_links(text_of(" ".join(mail.subject.split()), longest=LONGEST_SUBJECT))
    text = _without_links(text_of(mail.text, longest=LONGEST_MAIL))
    if not (subject and text):
        raise MailEmptyError
    _require_allowance(person, now)
    return OfferMail.objects.create(
        version=version, to=to, subject=subject, text=text, asked_by=person, asked_at=now
    )


def _without_links(text: str) -> str:
    """why: the system adds the link itself, and a pasted one would stay open in the database."""
    return _WORD.sub(lambda word: "" if _LINK.search(word[0]) else word[0], text).strip()


def _require_allowance(person: StaffUser, now: datetime) -> None:
    # why: mails asked for at once would all see the same count.
    lock_name(f"offers.mail:{person.pk}")
    for time, most in MOST_MAILS.items():
        if OfferMail.objects.filter(asked_by=person, asked_at__gt=now - time).count() >= most:
            raise TooManyMailsError(retry_after=int(time.total_seconds()))


def require_still_wanted(mail: OfferMail, now: datetime) -> None:
    person = mail.asked_by
    may_send = has_permission(person, OFFERS_SEND) and is_on(MODULE.code, person)
    if not (may_send and may_sign(person, BusinessLine(mail.version.offer.line))):
        raise MailLostError(WhyNotMailed.STOPPED)
    try:
        require_worth_mailing(mail.version, now)
    except DomainError:
        raise MailLostError(WhyNotMailed.CHANGED) from None


def send_out(mail: OfferMail) -> None:
    post = cast("Mailer | None", mailer())
    if post is None:
        raise MailUnavailableError
    post.send(_letter_of(mail))


def _letter_of(mail: OfferMail) -> Letter:
    version = mail.version
    kept = OfferPdf.objects.filter(version=version).first()
    if kept is None:
        # The printout is a separate reaction and may come a moment later.
        raise MailUnavailableError
    address = address_of(version)
    link = f"\n\nOfertę otworzysz też tutaj: {address}" if address else ""
    return Letter(
        id=str(mail.pk),
        to=mail.to,
        reply_to=_who_answers(version),
        subject=mail.subject,
        text=mail.text + link,
        file_name=f"Oferta {version.offer.number.replace('/', '-')}.pdf",
        pdf=file_storage().open(kept.sha256).read(),
    )


def _who_answers(version: OfferVersion) -> str:
    """Whoever made the offer, unless the offer does not name them or they no longer work here."""
    if Block.CONTACT in version.blocks and version.issuer.is_active:
        return str(version.issuer.email)
    return company().email


def why_late(mail_id: UUID) -> WhyNotMailed:
    has_file = OfferPdf.objects.filter(version__mails=mail_id).exists()
    return WhyNotMailed.LATE if has_file else WhyNotMailed.NO_FILE


def waiting_mail(offer: Offer, mail_id: UUID) -> OfferMail:
    """Locked, so two workers never send the same one."""
    waiting = OfferMail.objects.select_for_update(of=("self",)).filter(
        pk=mail_id, version__offer=offer, went_out_at=None, failed_at=None
    )
    mail = waiting.select_related("version__offer", "version__issuer", "asked_by").first()
    if mail is None:
        raise MailNotWaitingError
    return mail


def who_asked(mail_id: UUID) -> UUID:
    asked_by: UUID = OfferMail.objects.get(pk=mail_id).asked_by_id
    return asked_by


def _filled(pattern: str, page: CustomerPage) -> str:
    said = {
        "number": page.number,
        "valid_until": in_words(page.valid_until),
        "issuer": page.issuer_name,
        "company": page.company.name,
    }
    lines = []
    for line in pattern.splitlines():
        filled = line
        for name, value in said.items():
            filled = filled.replace(f"{{{name}}}", value)
        # A line that was only a name that the offer does not show.
        if filled.strip() or not line.strip():
            lines.append(filled)
    return "\n".join(lines)
