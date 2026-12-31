"""What every change of an offer answers with."""

from collections.abc import Callable
from datetime import date
from typing import Any
from uuid import UUID

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.offers.api.outgoing import OfferProblemSerializer, OfferSerializer
from apps.offers.application.errors import OfferChangedError
from apps.offers.application.queries import offer_card
from core.auth.api.base import clock, own_account
from core.calendar.business_calendar import company_day

CHANGED = {200: OfferSerializer, (409, "application/problem+json"): OfferProblemSerializer}


def today() -> date:
    return company_day(clock.now())


def card(request: Request, pk: UUID) -> dict[str, Any]:
    return OfferSerializer(offer_card(own_account(request), pk, day=today())).data


def saved(view: APIView, request: Request, pk: UUID, change: Callable[[], None]) -> Response:
    """The offer after the change. Whoever comes second sees at once what the first one saved."""
    try:
        change()
    except OfferChangedError as error:
        refusal = view.handle_exception(error)
        # The same card as after a success, so also without costs for those who may not see them.
        refusal.data["current"] = card(request, pk)
        return refusal
    return Response(card(request, pk))
