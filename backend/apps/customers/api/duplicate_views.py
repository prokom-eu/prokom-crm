"""Two cards of one customer: the questions and the answers."""

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.customers.api.incoming import DuplicatesOfSerializer, MergeSerializer
from apps.customers.api.outgoing import DuplicatesSerializer
from apps.customers.application.commands import dismiss_duplicate, merge_customers, undo_merge
from apps.customers.application.queries import duplicates_to_decide
from apps.customers.permissions import CUSTOMERS_EDIT, CUSTOMERS_VIEW
from core.actions.api.context import context_of
from core.api.serializers import AddedSerializer
from core.auth.api.base import data_of, documented, own_account
from core.auth.api.serializers import EmptySerializer
from core.permissions.api.permissions import RequirePermission


class DuplicatesView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CUSTOMERS_VIEW

    @extend_schema(parameters=[DuplicatesOfSerializer])
    @documented("customer_duplicates", DuplicatesSerializer, problems=(400, 401, 403, 404))
    def get(self, request: Request) -> Response:
        asked = DuplicatesOfSerializer(data=request.query_params.dict())
        asked.is_valid(raise_exception=True)
        page = duplicates_to_decide(
            own_account(request), customer_id=asked.validated_data.get("customer")
        )
        return Response(DuplicatesSerializer(page).data)


class DismissDuplicateView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CUSTOMERS_EDIT

    @documented(
        "customer_duplicate_dismiss",
        None,
        body=EmptySerializer,
        problems=(400, 401, 404, 409),
        status=204,
    )
    def post(self, request: Request, pk: UUID) -> Response:
        data_of(request)
        dismiss_duplicate(context_of(request), pair_id=pk)
        return Response(status=204)


class MergeIntoView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CUSTOMERS_EDIT

    @documented(
        "customer_merge",
        AddedSerializer,
        body=MergeSerializer,
        problems=(400, 401, 404, 409),
        status=201,
        with_key=True,
    )
    def post(self, request: Request, pk: UUID) -> Response:
        """The card from the address disappears into the target. Gives the number for undoing."""
        given = data_of(request, MergeSerializer)
        merge = merge_customers(context_of(request), source_id=pk, **given)
        return Response(AddedSerializer({"id": merge}).data, status=201)


class MergeView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CUSTOMERS_EDIT

    @documented("customer_merge_undo", None, problems=(401, 403, 404, 409), status=204)
    def delete(self, request: Request, pk: UUID) -> Response:
        undo_merge(context_of(request), merge_id=pk)
        return Response(status=204)
