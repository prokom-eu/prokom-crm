"""For the automation that runs at night. Never for an answer to a person: it asks for no right."""

from datetime import date
from uuid import UUID

from django.db.models import OuterRef, Subquery

from apps.offers.domain.states import OfferState
from apps.offers.models import Offer, OfferVersion


def outdated_offers(today: date) -> list[UUID]:
    """Those at the customer whose last day has passed. Each one gets `offers.expire`."""
    newest = OfferVersion.objects.filter(offer=OuterRef("pk")).order_by("-number")
    offers = Offer.objects.filter(state=OfferState.SENT).annotate(
        last_day=Subquery(newest.values("valid_until")[:1])
    )
    return [*offers.filter(last_day__lt=today).order_by("pk").values_list("pk", flat=True)]
