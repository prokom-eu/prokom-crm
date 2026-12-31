"""Offers: the list, one offer with what it says, and counting without saving."""

from datetime import date
from typing import Any
from uuid import UUID

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.offers.api.incoming import (
    ChangedOfferSerializer,
    ContentWrittenSerializer,
    NewOfferSerializer,
    OfferSearchSerializer,
    content_of,
)
from apps.offers.api.outgoing import (
    OfferPageSerializer,
    OfferProblemSerializer,
    OfferSerializer,
    OfferVersionSerializer,
)
from apps.offers.application.commands import create_offer, edit_offer
from apps.offers.application.dto import OfferFilters
from apps.offers.application.errors import OfferChangedError
from apps.offers.application.queries import offer_card, offer_list, preview, version_card
from apps.offers.permissions import OFFERS_EDIT, OFFERS_VIEW
from core.actions.api.context import context_of
from core.api.serializers import AddedSerializer
from core.auth.api.base import clock, data_of, documented, own_account
from core.calendar.business_calendar import company_day
from core.permissions.api.permissions import RequirePermission
from core.permissions.application.access import require_permission


class OffersView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_EDIT

    @documented(
        "offer_add",
        AddedSerializer,
        body=NewOfferSerializer,
        problems=(400, 401, 404, 409),
        status=201,
        with_key=True,
    )
    def post(self, request: Request) -> Response:
        given = data_of(request, NewOfferSerializer)
        added = create_offer(context_of(request), **given)
        return Response(AddedSerializer({"id": added}).data, status=201)


class OfferSearchView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_VIEW

    @documented(
        "offer_search", OfferPageSerializer, body=OfferSearchSerializer, problems=(400, 401, 404)
    )
    def post(self, request: Request) -> Response:
        given = data_of(request, OfferSearchSerializer)
        after = given.pop("after", None)
        found = offer_list(own_account(request), OfferFilters(**given), after=after)
        return Response(OfferPageSerializer(found).data)


class OfferView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_VIEW

    @documented("offer", OfferSerializer, problems=(401, 403, 404))
    def get(self, request: Request, pk: UUID) -> Response:
        return Response(_card(request, pk))

    @documented(
        "offer_edit",
        {200: OfferSerializer, (409, "application/problem+json"): OfferProblemSerializer},
        body=ChangedOfferSerializer,
        problems=(400, 401, 404),
    )
    def put(self, request: Request, pk: UUID) -> Response:
        """Everything that the offer says, also what stays the same. Answers with what is saved."""
        # why: the answer to a person without the right is a refusal, not mistakes in the form.
        require_permission(own_account(request), OFFERS_EDIT)
        given = data_of(request, ChangedOfferSerializer)
        content = content_of(given["content"])
        try:
            edit_offer(context_of(request), offer_id=pk, version=given["version"], content=content)
        except OfferChangedError as error:
            # Whoever comes second sees at once what the first one has saved. It is the same card
            # as in `get`, so also without costs for those who may not see them.
            refusal = self.handle_exception(error)
            refusal.data["current"] = _card(request, pk)
            return refusal
        return Response(_card(request, pk))


class OfferPreviewView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_EDIT

    @documented(
        "offer_preview",
        OfferVersionSerializer,
        body=ContentWrittenSerializer,
        problems=(400, 401, 404, 409),
    )
    def post(self, request: Request, pk: UUID) -> Response:
        """What saving would give. Saves nothing."""
        content = content_of(data_of(request, ContentWrittenSerializer))
        counted = preview(own_account(request), pk, content, day=_today())
        return Response(OfferVersionSerializer(counted).data)


class OfferVersionView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_VIEW

    @documented("offer_version", OfferVersionSerializer, problems=(401, 403, 404))
    def get(self, request: Request, pk: UUID, number: int) -> Response:
        version = version_card(own_account(request), pk, number, day=_today())
        return Response(OfferVersionSerializer(version).data)


def _card(request: Request, pk: UUID) -> dict[str, Any]:
    return OfferSerializer(offer_card(own_account(request), pk, day=_today())).data


def _today() -> date:
    return company_day(clock.now())
