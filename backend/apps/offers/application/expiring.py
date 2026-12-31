"""For an automation run by the clock. Never for an answer to a person: it asks for no right."""

from datetime import date, timedelta
from uuid import UUID

from django.db.models import OuterRef, Subquery

from apps.offers.application.rules import ENDING_DAYS
from apps.offers.domain.states import OfferState
from apps.offers.models import Offer, OfferVersion
from core.settings.application.queries import current

_ONE_DAY = timedelta(days=1)


def outdated_offers(today: date) -> list[UUID]:
    """Those at the customer whose last day has passed. Each one gets `offers.expire`."""
    return [pk for pk, _number, _told in _with_last_day(date.min, today - _ONE_DAY)]


def ending_offers(today: date) -> list[UUID]:
    """Those whose last day is near and nobody has been told yet; `offers.remind_ending`."""
    near = today + timedelta(days=current(ENDING_DAYS))
    return [pk for pk, number, told in _with_last_day(today, near) if told != number]


def _with_last_day(first: date, last: date) -> list[tuple[UUID, int, int | None]]:
    """Of the newest version: the offer, the number of the version and the one told about."""
    newest = OfferVersion.objects.filter(offer=OuterRef("pk")).order_by("-number")
    offers = Offer.objects.filter(state=OfferState.SENT).annotate(
        last_day=Subquery(newest.values("valid_until")[:1]),
        last_number=Subquery(newest.values("number")[:1]),
    )
    in_order = offers.filter(last_day__range=(first, last)).order_by("last_day", "pk")
    return [*in_order.values_list("pk", "last_number", "ending_told_for")]
