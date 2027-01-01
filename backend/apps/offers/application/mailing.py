"""The mail that carries an offer to the customer (docs/07 §5).

A person asks for it, and only then the system sends it, once the file of the version is kept.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import cast
from uuid import UUID

from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from apps.customers.application.work import email_of, named_customers
from apps.offers.application.content import text_of
from apps.offers.application.errors import (
    MailAddressError,
    MailEmptyError,
    MailNotWaitingError,
    MailOffError,
    MailUnavailableError,
)
from apps.offers.application.links import address_of
from apps.offers.application.page import CustomerPage, page_for_staff
from apps.offers.application.ports import Letter, Mailer
from apps.offers.application.printout import in_words
from apps.offers.application.rules import LONGEST_MAIL, MAIL_TEXTS
from apps.offers.models import Offer, OfferMail, OfferPdf, OfferVersion
from apps.offers.permissions import OFFERS_SEND
from config.container import file_storage, mailer
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.permissions.application.access import require_permission
from core.permissions.application.records import RecordDeniedError, get_visible
from core.settings.application.queries import current

LONGEST_SUBJECT = 200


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
    # Without a card that this person sees, every address stays hidden.
    sees = customer_id is None or customer_id in named_customers(user, {customer_id})
    return MailDraft(
        to=email_of(user, customer_id) if customer_id else "",
        subject=f"Oferta {page.number}",
        text=_filled(current(MAIL_TEXTS[BusinessLine(offer.line)]), page),
        may_send=mailer() is not None,
        earlier=[*version.mails.select_related("asked_by")] if sees else [],
    )


def keep_mail(version: OfferVersion, mail: MailData, person: StaffUser, now: datetime) -> OfferMail:
    if mailer() is None:
        raise MailOffError
    to = mail.to.strip()
    try:
        validate_email(to)
    except ValidationError:
        raise MailAddressError from None
    # One line, whatever somebody pastes: a second one could pretend to be a header.
    subject = text_of(" ".join(mail.subject.split()), longest=LONGEST_SUBJECT)
    text = text_of(mail.text, longest=LONGEST_MAIL)
    if not (subject and text):
        raise MailEmptyError
    return OfferMail.objects.create(
        version=version, to=to, subject=subject, text=text, asked_by=person, asked_at=now
    )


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
        # The answer of the customer goes to the person who made the offer, not to a mailbox
        # that nobody reads.
        reply_to=version.issuer.email,
        subject=mail.subject,
        text=mail.text + link,
        file_name=f"Oferta {version.offer.number.replace('/', '-')}.pdf",
        pdf=file_storage().open(kept.sha256).read(),
    )


def waiting_mail(offer: Offer, mail_id: UUID) -> OfferMail:
    """Locked, so two workers never send the same one."""
    waiting = OfferMail.objects.select_for_update(of=("self",)).filter(
        pk=mail_id, version__offer=offer, went_out_at=None, failed_at=None
    )
    mail = waiting.select_related("version__offer", "version__issuer").first()
    if mail is None:
        raise MailNotWaitingError
    return mail


def sender_of(mail_id: UUID) -> list[StaffUser]:
    asked = OfferMail.objects.filter(pk=mail_id).values("asked_by")
    return [*StaffUser.objects.filter(pk__in=asked)]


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
