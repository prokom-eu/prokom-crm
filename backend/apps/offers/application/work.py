"""An offer for an automation, which has no records of its own. Never for an answer to a person."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from apps.offers.models import Offer
from core.permissions.application.records import RecordDeniedError


@dataclass(frozen=True, slots=True)
class OfferForRule:
    id: UUID
    number: str
    answer_due_at: datetime | None


def offer_for_rule(offer_id: UUID) -> OfferForRule:
    offer = Offer.objects.filter(pk=offer_id).first()
    if offer is None:
        raise RecordDeniedError
    return OfferForRule(offer.pk, offer.number, offer.answer_due_at)
