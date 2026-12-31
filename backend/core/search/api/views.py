from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.auth.api.base import data_of, documented, own_account
from core.permissions.api.permissions import RequirePermission
from core.search.api.serializers import HitsSerializer, WantedSerializer
from core.search.application.queries import search
from core.search.permissions import SEARCH_USE


class SearchView(APIView):
    """In the body, not in the address: a phone of a customer would stay in the logs."""

    permission_classes = (RequirePermission,)
    required_permission = SEARCH_USE

    @documented("search", HitsSerializer, body=WantedSerializer, problems=(400, 401, 403))
    def post(self, request: Request) -> Response:
        data = data_of(request, WantedSerializer)
        return Response(HitsSerializer({"hits": search(own_account(request), data["text"])}).data)
