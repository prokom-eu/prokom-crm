"""Steps shared by the actions of this app."""

from datetime import date
from uuid import UUID

from apps.cases.application.work import CaseForWork, case_for_change
from apps.customers.application.queries import customer_card
from apps.customers.application.work import same_customer, sees_customer
from apps.offers.application.content import BuiltVariant
from apps.offers.application.errors import (
    OfferCaseClosedError,
    OfferChangedError,
    OfferFrozenError,
)
from apps.offers.application.rules import NUMBER_PATTERN
from apps.offers.domain.pricing import Basis
from apps.offers.domain.states import OfferKind, OfferState
from apps.offers.models import Offer, OfferLine, OfferNumber, OfferVariant, OfferVersion
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.domain.ids import ObjectRef
from core.domain.lines import BusinessLine
from core.permissions.application.records import RecordDeniedError
from core.settings.application.queries import current


def ref(offer: Offer) -> ObjectRef:
    return ObjectRef("offer", offer.pk)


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


def offer_for_change(ctx: Context, offer_id: UUID, version: int) -> Offer:
    """Locked until the action ends. `version` is the one that the person has on the screen."""
    offer = Offer.objects.select_for_update().filter(pk=offer_id).first()
    if offer is None:
        raise RecordDeniedError
    ctx.require_object(offer)
    if offer.version != version:
        raise OfferChangedError
    return offer


def newest_version(offer: Offer) -> OfferVersion:
    return offer.versions.select_related("issuer").order_by("-number")[0]


def draft_of(offer: Offer) -> OfferVersion:
    """The only version that anybody may still write in."""
    if offer.state != OfferState.DRAFT:
        raise OfferFrozenError
    return newest_version(offer)


def save_content(version: OfferVersion, variants: list[BuiltVariant]) -> None:
    """Everything at once, so nothing is left of what the person has taken away."""
    version.save()
    version.variants.all().delete()
    OfferVariant.objects.bulk_create([one.variant for one in variants])
    OfferLine.objects.bulk_create([line for one in variants for line in one.lines])


def save_change(offer: Offer) -> None:
    offer.version += 1
    offer.save()


def customer_changed(offer: Offer, customer_of_case: UUID | None) -> bool:
    """A merged card is still the same customer."""
    kept = offer.customer_id
    if kept == customer_of_case:
        return False
    if kept is None or customer_of_case is None:
        return True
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
