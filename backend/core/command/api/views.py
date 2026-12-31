from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.auth.api.base import data_of, documented, own_account
from core.calendar.clock import SystemClock
from core.command.api.serializers import ProposalsSerializer, SentenceSerializer
from core.command.application.proposals import propose
from core.permissions.api.permissions import RequirePermission
from core.search.permissions import SEARCH_USE


class SentenceView(APIView):
    """Says what would happen and does nothing. The text stays out of the address and the logs."""

    permission_classes = (RequirePermission,)
    required_permission = SEARCH_USE

    @documented(
        "command_parse", ProposalsSerializer, body=SentenceSerializer, problems=(400, 401, 403)
    )
    def post(self, request: Request) -> Response:
        text = data_of(request, SentenceSerializer)["text"]
        proposals = propose(own_account(request), text, SystemClock())
        return Response(ProposalsSerializer({"proposals": proposals}).data)
