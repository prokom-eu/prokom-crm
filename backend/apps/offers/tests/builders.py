"""Offers for tests. Companies, people and amounts are made up."""

from uuid import UUID

from apps.offers.application.commands import create_offer
from apps.offers.domain.states import OfferKind
from apps.offers.models import Offer
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from tests.company import as_, boss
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
