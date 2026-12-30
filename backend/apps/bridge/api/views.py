"""Computers in the company and their tokens, for the owner of the system."""

from uuid import UUID

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.bridge.api.serializers import (
    AddedClientSerializer,
    ClientsSerializer,
    NewClientSerializer,
    TokenSerializer,
)
from apps.bridge.application.commands import add_client, issue_token, withdraw_token
from apps.bridge.application.queries import client_states
from apps.bridge.application.tokens import digest_of, new_token
from apps.bridge.permissions import BRIDGE_MANAGE
from core.actions.api.context import context_of
from core.auth.api.base import data_of, documented
from core.auth.api.serializers import EmptySerializer
from core.auth.api.sessions import require_confirmation
from core.permissions.api.permissions import RequirePermission


class ClientsView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = BRIDGE_MANAGE

    @documented("bridge_clients", ClientsSerializer, problems=(401, 403))
    def get(self, _request: Request) -> Response:
        return Response(ClientsSerializer({"clients": client_states()}).data)

    @documented(
        "bridge_client_add",
        AddedClientSerializer,
        body=NewClientSerializer,
        problems=(400, 401, 409),
        status=201,
        with_key=True,
    )
    def post(self, request: Request) -> Response:
        name = data_of(request, NewClientSerializer)["name"]
        added = add_client(context_of(request), name=name)
        return Response(AddedClientSerializer({"id": added}).data, status=201)


class ClientTokenView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = BRIDGE_MANAGE

    @documented(
        "bridge_token_issue",
        TokenSerializer,
        body=EmptySerializer,
        problems=(401, 404),
        status=201,
    )
    def post(self, request: Request, pk: UUID) -> Response:
        # why: a stolen session must not be enough to connect a foreign computer.
        require_confirmation(request._request)
        data_of(request)
        token = new_token()
        issue_token(context_of(request), client_id=pk, token_digest=digest_of(token))
        return Response(TokenSerializer({"token": token}).data, status=201)

    @documented("bridge_token_withdraw", None, problems=(401, 403, 404), status=204)
    def delete(self, request: Request, pk: UUID) -> Response:
        # No confirmation: cutting a computer off has to be quick, and a new token brings it back.
        withdraw_token(context_of(request), client_id=pk)
        return Response(status=204)
