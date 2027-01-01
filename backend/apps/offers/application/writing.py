"""Steps shared by the actions of this app."""

from collections.abc import Sequence
from datetime import date, datetime
from typing import TypedDict
from uuid import UUID

from django.db.models import Exists, OuterRef, Prefetch, QuerySet

from apps.cases.application.answer_time import answer_by
from apps.cases.application.commands import close_case
from apps.cases.application.errors import InvalidOutcomeReasonError
from apps.cases.application.queries import case_card, reasons
from apps.cases.application.work import CaseForWork, case_for_change, case_for_rule
from apps.customers.application.queries import customer_card
from apps.customers.application.work import same_customer, sees_customer
from apps.offers.application.content import BuiltVariant, may_sign
from apps.offers.application.deputies import may_approve
from apps.offers.application.errors import (
    OfferCaseClosedError,
    OfferChangedError,
    OfferCustomerChangedError,
    OfferEmptyError,
    OfferFrozenError,
    OfferIssuerError,
    OfferOutdatedError,
    OfferVariantMissingError,
    OfferWaitingError,
)
from apps.offers.application.rules import NUMBER_PATTERN, valid_until
from apps.offers.domain.content import Layout, LineKind
from apps.offers.domain.pricing import Basis
from apps.offers.domain.states import OfferKind, OfferState, OfferStateError, require_move
from apps.offers.models import Offer, OfferLine, OfferNumber, OfferVariant, OfferVersion
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.calendar.business_calendar import company_day
from core.domain.ids import ObjectRef
from core.domain.lines import BusinessLine
from core.permissions.application.records import RecordDeniedError
from core.settings.application.queries import current


def ref(offer: Offer) -> ObjectRef:
    return ObjectRef("offer", offer.pk)


class About(TypedDict):
    subject: ObjectRef
    customer_id: UUID | None
    case_id: UUID


def about(offer: Offer) -> About:
    """What every event of an offer says about its place."""
    return About(subject=ref(offer), customer_id=offer.customer_id, case_id=offer.case_id)


def next_number(line: BusinessLine, today: date) -> str:
    """Two people at once wait for each other here, so they never get the same one."""
    place = OfferNumber.objects.filter(line=line, year=today.year, month=today.month)
    OfferNumber.objects.get_or_create(line=line, year=today.year, month=today.month)
    counter = place.select_for_update().get()
    counter.last += 1
    counter.save()
    return current(NUMBER_PATTERN).write(line, today, counter.last)


def open_case(person: StaffUser, case_id: UUID) -> CaseForWork:
    """Locked, so nobody closes it or changes its customer until the end of the action."""
    case = case_for_change(person, case_id)
    if not case.is_open:
        raise OfferCaseClosedError
    return case


def require_open_case(offer: Offer) -> None:
    """For a reminder: nobody waits for an offer in a closed case."""
    if not case_for_rule(offer.case_id).is_open:
        raise OfferCaseClosedError


def locked_offer(ctx: Context, offer_id: UUID) -> Offer:
    """Nobody else changes it until the end of the action."""
    return _allowed(ctx, Offer.objects.select_for_update(), offer_id)


def unlocked_offer(ctx: Context, offer_id: UUID) -> Offer:
    """For an action that changes nothing in the offer itself and may take a few seconds."""
    return _allowed(ctx, Offer.objects.all(), offer_id)


def _allowed(ctx: Context, among: QuerySet[Offer], offer_id: UUID) -> Offer:
    offer = among.filter(pk=offer_id).first()
    if offer is None:
        raise RecordDeniedError
    ctx.require_object(offer)
    return offer


def offer_for_change(ctx: Context, offer_id: UUID, version: int) -> Offer:
    """`version` is the one that the person has on the screen."""
    offer = locked_offer(ctx, offer_id)
    if offer.version != version:
        raise OfferChangedError
    return offer


def new_offer(ctx: Context, case: CaseForWork, kind: OfferKind) -> tuple[Offer, OfferVersion]:
    """With an empty first version, which is not saved yet."""
    person, now = ctx.require_person(), ctx.clock.now()
    today = company_day(now)
    offer = Offer.objects.create(
        number=next_number(case.line, today),
        kind=kind,
        case_id=case.id,
        customer_id=case.customer_id,
        line=case.line,
        answer_due_at=promised_answer(kind, case, now),
        created_by=person,
        created_at=now,
    )
    first = OfferVersion(
        offer=offer,
        number=1,
        basis=usual_basis(person, kind, case.customer_id),
        issuer=person,
        valid_until=valid_until(kind, today),
        created_at=now,
    )
    return offer, first


def promised_answer(kind: OfferKind, case: CaseForWork, now: datetime) -> datetime | None:
    """The first offer keeps the promise of the case, the later ones begin a new time."""
    if kind != OfferKind.QUICK and case.answer_by:
        return case.answer_by
    return new_answer_due(kind, case.line, now)


def new_answer_due(kind: OfferKind, line: BusinessLine, now: datetime) -> datetime | None:
    """As if the customer has just asked. A quick offer is given at once."""
    return None if kind == OfferKind.QUICK else answer_by(line, now)


def newest_version(offer: Offer) -> OfferVersion:
    return offer.versions.select_related("issuer").order_by("-number")[0]


def draft_of(offer: Offer, person: StaffUser, day: date) -> OfferVersion:
    """The only version that anybody may still write in."""
    if offer.state == OfferState.WAITING and not may_approve(person, day):
        raise OfferWaitingError
    if offer.state not in {OfferState.DRAFT, OfferState.WAITING, OfferState.APPROVED}:
        raise OfferFrozenError
    return newest_version(offer)


def saved_content(version: OfferVersion) -> list[BuiltVariant]:
    in_order = Prefetch("lines", OfferLine.objects.order_by("position"))
    variants = version.variants.order_by("position").prefetch_related(in_order)
    return [BuiltVariant(one, tuple(one.lines.all())) for one in variants]


def save_content(version: OfferVersion, variants: Sequence[BuiltVariant]) -> None:
    """Everything at once, so nothing is left of what the person has taken away."""
    if version.sent_at:
        raise OfferFrozenError
    version.save()
    version.variants.all().delete()
    OfferVariant.objects.bulk_create([one.variant for one in variants])
    OfferLine.objects.bulk_create([line for one in variants for line in one.lines])


def require_sent_once(offer: Offer) -> None:
    """A draft, also one with the owner, is changed and not replaced by a new version."""
    if offer.state in {OfferState.DRAFT, OfferState.WAITING, OfferState.APPROVED}:
        raise OfferStateError(state=offer.state)


def move(offer: Offer, state: OfferState) -> None:
    require_move(OfferState(offer.state), state)
    offer.state = state


def require_in_force(version: OfferVersion, today: date) -> None:
    """The last day still counts."""
    if version.valid_until < today:
        raise OfferOutdatedError


def require_something_to_pay_for(version: OfferVersion) -> None:
    priced = OfferLine.objects.filter(variant=OuterRef("pk")).exclude(kind=LineKind.TEXT)
    if version.variants.filter(~Exists(priced)).exists():
        raise OfferEmptyError


def require_complete(person: StaffUser, offer: Offer, version: OfferVersion, now: datetime) -> None:
    """The same before asking for an approval and before sending: nobody approves in vain."""
    if customer_changed(offer, open_case(person, offer.case_id).customer_id):
        raise OfferCustomerChangedError
    if not may_sign(version.issuer, BusinessLine(offer.line)):
        raise OfferIssuerError
    require_in_force(version, company_day(now))
    require_something_to_pay_for(version)


def chosen_variant(version: OfferVersion, variant_id: UUID | None) -> OfferVariant:
    """A set has one, so nobody has to name it."""
    variants = version.variants.all()
    if version.layout == Layout.SET and variant_id is None:
        return variants.get()
    chosen = variants.filter(pk=variant_id).first() if variant_id else None
    if chosen is None:
        raise OfferVariantMissingError
    return chosen


def win_case(ctx: Context, offer: Offer, *, reason_id: UUID, why: str) -> None:
    person = ctx.require_person()
    reason = next((one for one in reasons(person) if one.id == reason_id), None)
    if reason is None or reason.outcome != "WON":
        raise InvalidOutcomeReasonError
    close_case(
        ctx,
        case_id=offer.case_id,
        version=case_card(person, offer.case_id).row.version,
        outcome=reason.outcome,
        reason_id=reason_id,
        why=why,
    )


def save_change(offer: Offer) -> None:
    offer.version += 1
    offer.save()


def customer_changed(offer: Offer, customer_of_case: UUID | None) -> bool:
    """A merged card is still the same customer."""
    kept = offer.customer_id
    if kept is None or customer_of_case is None:
        return kept != customer_of_case
    return not same_customer(kept, customer_of_case)


def usual_basis(person: StaffUser, kind: OfferKind, customer_id: UUID | None) -> Basis:
    """Gross at the counter and for a private person, net for a company and an institution."""
    if kind is OfferKind.QUICK or _is_private(person, customer_id):
        return Basis.GROSS
    return Basis.NET


def _is_private(person: StaffUser, customer_id: UUID | None) -> bool:
    # why: a card that this person may not see must not show itself through the offer.
    if customer_id is None or not sees_customer(person, customer_id):
        return False
    return customer_card(person, customer_id).kind == "PERSON"
