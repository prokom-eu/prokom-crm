"""Open to the whole internet: whoever has the link reads one offer and changes nothing."""

from datetime import timedelta

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.exceptions import ParseError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.offers.api.public_serializers import PublicOfferSerializer
from apps.offers.application.errors import OfferLinkUnknownError
from apps.offers.application.links import offer_under
from core.auth.api.base import clock, documented
from core.auth.api.client_address import client_address
from core.auth.application.throttling import Scope, reserve_attempt
from core.auth.domain.attempts import AttemptLimit, network_of

# Only wrong tokens count, so a whole company behind one address reads its offers in peace.
_GUESSES = AttemptLimit(count=30, period=timedelta(minutes=15))
# why a header: addresses get into logs of servers, and this one opens an offer.
TOKEN = "X-Offer-Token"  # noqa: S105 why: a name of a header
_TOKEN_HEADER = OpenApiParameter(TOKEN, str, OpenApiParameter.HEADER, required=True)


class PublicOfferView(APIView):
    @property
    def default_response_headers(self) -> dict[str, str]:
        """Also of a refusal."""
        return {
            **super().default_response_headers,
            "X-Robots-Tag": "noindex, nofollow",
            "Referrer-Policy": "no-referrer",
        }

    @extend_schema(parameters=[_TOKEN_HEADER])
    @documented("public_offer", PublicOfferSerializer, problems=(400, 404, 410, 429))
    def get(self, request: Request) -> Response:
        token = request.headers.get(TOKEN)
        if token is None:
            raise ParseError
        try:
            opened = offer_under(token, now=clock.now())
        except OfferLinkUnknownError:
            address = network_of(client_address(request._request))
            reserve_attempt(Scope.PUBLIC_LINK, address, _GUESSES, clock=clock)
            raise
        return Response(PublicOfferSerializer(opened).data)
