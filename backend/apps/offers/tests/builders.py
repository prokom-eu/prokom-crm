"""Offers for tests. Companies, people and amounts are made up."""

from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from apps.offers.application.commands import (
    approve_offer,
    ask_approval,
    create_offer,
    edit_offer,
    keep_pdf,
    mark_sent,
    send_mail,
    send_unapproved,
)
from apps.offers.application.content import counted
from apps.offers.application.dto import (
    LineData,
    LineShown,
    OfferCard,
    VariantData,
    VersionData,
)
from apps.offers.application.mailing import MailData
from apps.offers.application.queries import offer_card
from apps.offers.application.writing import save_content
from apps.offers.domain.approval import WithoutReason
from apps.offers.domain.content import Layout, LineKind
from apps.offers.domain.pricing import Basis
from apps.offers.domain.states import OfferKind
from apps.offers.models import Offer, OfferMail, OfferVersion
from apps.offers.permissions import OFFERS_EDIT
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW
from core.calendar.clock import FixedClock
from core.domain.lines import BusinessLine
from core.permissions.models import AccessSwitch
from core.permissions.switches import SwitchKind
from tests.company import as_, boss
from tests.goods import TODAY, pln
from tests.work import led_by


def offer_in(case_id: UUID, kind: OfferKind = OfferKind.FULL) -> Offer:
    return Offer.objects.get(pk=create_offer(as_(boss()), case_id=case_id, kind=kind))


def offer(
    owner: StaffUser | None = None,
    line: BusinessLine = BusinessLine.BUSINESS,
    kind: OfferKind = OfferKind.FULL,
) -> Offer:
    """In a new case that this person leads; without anybody named, the owner of the company."""
    return offer_in(led_by(owner or boss(), line).pk, kind)


def free_offer() -> Offer:
    """Nobody leads it yet."""
    case_id = led_by(boss(), BusinessLine.BUSINESS).pk
    pk = create_offer(as_(boss()), case_id=case_id, kind=OfferKind.FULL, is_to_take=True)
    return Offer.objects.get(pk=pk)


def line_seen(known: Offer) -> tuple[UUID, int]:
    """The first line as it stands on a fresh screen: its identifier and version."""
    line = lines_of(card(boss(), known))[0]
    if line.id is None:
        raise AssertionError
    return line.id, line.version


def offer_with_everything(person: StaffUser, pk: UUID) -> None:
    """Under this identifier, in a case that is there already, so every address leads to it."""
    added = Offer.objects.create(
        pk=pk,
        number="BIZ/2027/01/999",
        kind=OfferKind.FULL,
        case_id=pk,
        line=BusinessLine.BUSINESS,
        created_by=person,
        created_at=NOW,
    )
    first = OfferVersion(
        offer=added,
        number=1,
        basis=Basis.NET,
        issuer=person,
        valid_until=TODAY,
        created_at=NOW,
    )
    save_content(first, [counted(first, 1, name="", lines=(), day=TODAY)])


def without_costs(user: StaffUser) -> StaffUser:
    AccessSwitch.objects.create(user=user, kind=SwitchKind.PURCHASE_PRICES, enabled=False)
    return user


def typed(name: str = "Kamera ćwiczebna", price: str = "100.00", **fields: Any) -> LineData:
    """A line that somebody has written by hand."""
    wanted = {
        "kind": LineKind.PRODUCT,
        "unit": "szt.",
        "vat_rate": "23",
        "unit_price": pln(price),
        **fields,
    }
    return LineData(name=name, **wanted)


def copied(catalog_id: UUID, price: str = "150.00", **fields: Any) -> LineData:
    """A product added from the catalog by one click."""
    wanted = {"kind": LineKind.PRODUCT, "unit_price": pln(price), **fields}
    return LineData(catalog_id=catalog_id, **wanted)


def again(line: LineShown, **changes: Any) -> LineData:
    """A line that the screen sends back, with what somebody has changed."""
    wanted = {
        "id": line.id,
        "kind": line.kind,
        "name": line.name,
        "description": line.description,
        "unit": line.unit,
        "vat_rate": line.vat_rate,
        "quantity": line.quantity or Decimal(1),
        "unit_price": None if line.unit_price is None else pln(str(line.unit_price)),
        "entered_as": line.entered_as or Basis.NET,
        "discount_percent": line.discount_percent,
        **changes,
    }
    return LineData(**wanted)


def saying(*lines: LineData, **fields: Any) -> VersionData:
    """One set with these lines."""
    wanted = {
        "layout": Layout.SET,
        "basis": Basis.NET,
        "issuer_id": boss().pk,
        "valid_until": TODAY,
        "variants": (VariantData(lines=lines),),
        **fields,
    }
    return VersionData(**wanted)


def write(user: StaffUser, known: Offer, content: VersionData) -> OfferCard:
    """Saved from a fresh screen."""
    known.refresh_from_db()
    edit_offer(as_(user), offer_id=known.pk, version=known.version, content=content)
    return card(user, known)


def written() -> Offer:
    """A draft that may be sent, after its second save."""
    known = offer()
    write(boss(), known, saying(typed()))
    known.refresh_from_db()
    return known


def waiting(owner: StaffUser | None = None, *lines: LineData, **fields: Any) -> Offer:
    """With the owner of the company; the third save."""
    known = offer(owner)
    write(boss(), known, saying(*(lines or (typed(),)), **fields))
    ask_approval(as_(owner or boss()), offer_id=known.pk, version=2)
    known.refresh_from_db()
    return known


def approved(owner: StaffUser | None = None, *lines: LineData, **fields: Any) -> Offer:
    known = waiting(owner, *lines, **fields)
    approve_offer(as_(boss()), offer_id=known.pk, version=3)
    known.refresh_from_db()
    return known


def without_owner(owner: StaffUser | None = None, sender: StaffUser | None = None) -> Offer:
    """At the customer, though nobody has approved it; the fourth save."""
    known = waiting(owner)
    send_unapproved(
        as_(sender or boss()), offer_id=known.pk, version=3, reason=WithoutReason.NO_ANSWER
    )
    known.refresh_from_db()
    return known


def outdated() -> Offer:
    """At the customer, and its last day was yesterday."""
    return sent_days_ago(2, TODAY - timedelta(days=1))


def ending() -> Offer:
    """At the customer for a week, with three days left."""
    return sent_days_ago(7, TODAY + timedelta(days=3))


def sent_days_ago(days: int, valid_until: date, owner: StaffUser | None = None) -> Offer:
    known = offer(owner)
    write(boss(), known, saying(typed(), valid_until=valid_until))
    then = replace(as_(boss()), clock=FixedClock(NOW - timedelta(days=days)))
    mark_sent(then, offer_id=known.pk, version=known.version + 1)
    known.refresh_from_db()
    return known


def sent(owner: StaffUser | None = None, *, line: LineData | None = None, **fields: Any) -> Offer:
    """Its first version is at the customer; the third save."""
    known = offer(owner)
    wanted = {"valid_until": TODAY + timedelta(days=7), **fields}
    write(boss(), known, saying(line or typed(), **wanted))
    mark_sent(as_(boss()), offer_id=known.pk, version=known.version + 1)
    known.refresh_from_db()
    return known


def letter(to: str = "klient@example.test", **fields: str) -> MailData:
    wanted = {"subject": "Oferta na kamery", "text": "Dzień dobry, przesyłamy ofertę.", **fields}
    return MailData(to=to, **wanted)


def mail_waiting() -> OfferMail:
    """Somebody has asked for it, the file is there, and the mailbox is the next step."""
    known = sent()
    mail_id = send_mail(as_(boss()), offer_id=known.pk, number=1, mail=letter())
    ctx = Context.for_schedule("offers.pdf", granted={OFFERS_EDIT}, clock=FixedClock(NOW))
    keep_pdf(ctx, offer_id=known.pk, number=1)
    return OfferMail.objects.get(pk=mail_id)


def card(user: StaffUser, known: Offer) -> OfferCard:
    return offer_card(user, known.pk, day=TODAY)


def lines_of(shown: OfferCard) -> tuple[LineShown, ...]:
    return tuple(line for variant in shown.content.variants for line in variant.lines)
