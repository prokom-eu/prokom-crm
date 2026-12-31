"""Cards of customers: the list, one card and its changes.

Every view asks for the right to look, and the action asks for the right to change.
"""

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.customers.api.incoming import (
    BeforeSerializer,
    ChangedCustomerSerializer,
    NewCustomerSerializer,
    OwnerSerializer,
    SearchSerializer,
)
from apps.customers.api.outgoing import (
    CustomerPageSerializer,
    CustomerSerializer,
    PossibleOwnersSerializer,
    TimelineSerializer,
)
from apps.customers.application.commands import (
    archive_customer,
    assign_owner,
    create_customer,
    edit_customer,
    note_call,
)
from apps.customers.application.dto import CardData, CustomerFilters, CustomerName, PersonData
from apps.customers.application.queries import (
    customer_card,
    customer_list,
    customer_timeline,
    possible_owners,
)
from apps.customers.permissions import CUSTOMERS_EDIT, CUSTOMERS_VIEW
from core.actions.api.context import context_of
from core.api.serializers import AddedSerializer
from core.auth.api.base import data_of, documented, own_account
from core.auth.api.serializers import EmptySerializer
from core.permissions.api.permissions import RequirePermission


class CustomersView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CUSTOMERS_EDIT

    @documented(
        "customer_add",
        AddedSerializer,
        body=NewCustomerSerializer,
        problems=(400, 401, 404, 409),
        status=201,
        with_key=True,
    )
    def post(self, request: Request) -> Response:
        given = data_of(request, NewCustomerSerializer)
        person = given.get("person")
        added = create_customer(
            context_of(request),
            card=CardData(**given["card"]),
            owner_id=given["owner_id"],
            person=PersonData(**person) if person else None,
        )
        return Response(AddedSerializer({"id": added}).data, status=201)


class CustomerSearchView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CUSTOMERS_VIEW

    # why: sent in the body, because people look for a phone or a name, and an address of a page
    # stays in logs and in the history of the browser.
    @documented(
        "customer_search", CustomerPageSerializer, body=SearchSerializer, problems=(400, 401, 404)
    )
    def post(self, request: Request) -> Response:
        given = data_of(request, SearchSerializer)
        after = CustomerName(**last) if (last := given.pop("after", None)) else None
        found = customer_list(own_account(request), CustomerFilters(**given), after=after)
        return Response(CustomerPageSerializer(found).data)


class CustomerView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CUSTOMERS_VIEW

    @documented("customer", CustomerSerializer, problems=(401, 403, 404))
    def get(self, request: Request, pk: UUID) -> Response:
        return Response(CustomerSerializer(customer_card(own_account(request), pk)).data)

    @documented(
        "customer_edit",
        None,
        body=ChangedCustomerSerializer,
        problems=(400, 401, 404, 409),
        status=204,
    )
    def put(self, request: Request, pk: UUID) -> Response:
        """The whole card: a field left out is empty."""
        given = data_of(request, ChangedCustomerSerializer)
        edit_customer(
            context_of(request),
            customer_id=pk,
            version=given["version"],
            card=CardData(**given["card"]),
        )
        return Response(status=204)


class PossibleOwnersView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CUSTOMERS_VIEW

    @documented("customer_possible_owners", PossibleOwnersSerializer, problems=(401, 403, 404))
    def get(self, request: Request) -> Response:
        owners = possible_owners(own_account(request))
        return Response(PossibleOwnersSerializer({"owners": owners}).data)


class CustomerOwnerView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CUSTOMERS_EDIT

    @documented(
        "customer_assign", None, body=OwnerSerializer, problems=(400, 401, 404, 409), status=204
    )
    def put(self, request: Request, pk: UUID) -> Response:
        owner_id = data_of(request, OwnerSerializer)["owner_id"]
        assign_owner(context_of(request), customer_id=pk, owner_id=owner_id)
        return Response(status=204)


class CustomerArchiveView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CUSTOMERS_EDIT

    @documented(
        "customer_archive", None, body=EmptySerializer, problems=(400, 401, 404, 409), status=204
    )
    def post(self, request: Request, pk: UUID) -> Response:
        data_of(request)
        archive_customer(context_of(request), customer_id=pk)
        return Response(status=204)


class CustomerCallsView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CUSTOMERS_EDIT

    @documented(
        "customer_note_call",
        None,
        body=EmptySerializer,
        problems=(400, 401, 404, 409),
        status=204,
        with_key=True,
    )
    def post(self, request: Request, pk: UUID) -> Response:
        data_of(request)
        note_call(context_of(request), customer_id=pk)
        return Response(status=204)


class CustomerTimelineView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CUSTOMERS_VIEW

    @extend_schema(parameters=[BeforeSerializer])
    @documented("customer_timeline", TimelineSerializer, problems=(400, 401, 403, 404))
    def get(self, request: Request, pk: UUID) -> Response:
        asked = BeforeSerializer(data=request.query_params.dict())
        asked.is_valid(raise_exception=True)
        history = customer_timeline(own_account(request), pk, **asked.validated_data)
        return Response(TimelineSerializer(history).data)
