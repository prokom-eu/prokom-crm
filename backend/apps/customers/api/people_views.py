"""People and addresses on a card, and what each person has agreed to."""

from uuid import UUID

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.customers.api.incoming import (
    AddressDataSerializer,
    ChangedPersonSerializer,
    ConsentDataSerializer,
    PersonDataSerializer,
)
from apps.customers.api.outgoing import AddedSerializer
from apps.customers.application.commands import (
    add_address,
    add_person,
    change_person,
    give_consent,
    withdraw_consent,
)
from apps.customers.application.dto import AddressData, ConsentData, PersonData
from apps.customers.permissions import CUSTOMERS_EDIT
from core.actions.api.context import context_of
from core.auth.api.base import data_of, documented
from core.permissions.api.permissions import RequirePermission


class CustomerPeopleView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CUSTOMERS_EDIT

    @documented(
        "customer_person_add",
        AddedSerializer,
        body=PersonDataSerializer,
        problems=(400, 401, 404, 409),
        status=201,
        with_key=True,
    )
    def post(self, request: Request, pk: UUID) -> Response:
        person = PersonData(**data_of(request, PersonDataSerializer))
        added = add_person(context_of(request), customer_id=pk, person=person)
        return Response(AddedSerializer({"id": added}).data, status=201)


class PersonView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CUSTOMERS_EDIT

    @documented(
        "customer_person_change",
        None,
        body=ChangedPersonSerializer,
        problems=(400, 401, 404, 409),
        status=204,
    )
    def put(self, request: Request, pk: UUID) -> Response:
        given = data_of(request, ChangedPersonSerializer)
        change_person(
            context_of(request),
            contact_id=pk,
            customer_id=given["customer_id"],
            version=given["version"],
            person=PersonData(**given["person"]),
        )
        return Response(status=204)


class PersonConsentsView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CUSTOMERS_EDIT

    @documented(
        "customer_consent_give",
        AddedSerializer,
        body=ConsentDataSerializer,
        problems=(400, 401, 404, 409),
        status=201,
        with_key=True,
    )
    def post(self, request: Request, pk: UUID) -> Response:
        consent = ConsentData(**data_of(request, ConsentDataSerializer))
        given = give_consent(context_of(request), contact_id=pk, consent=consent)
        return Response(AddedSerializer({"id": given}).data, status=201)


class ConsentView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CUSTOMERS_EDIT

    @documented("customer_consent_withdraw", None, problems=(401, 403, 404, 409), status=204)
    def delete(self, request: Request, pk: UUID) -> Response:
        withdraw_consent(context_of(request), consent_id=pk)
        return Response(status=204)


class CustomerAddressesView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CUSTOMERS_EDIT

    @documented(
        "customer_address_add",
        AddedSerializer,
        body=AddressDataSerializer,
        problems=(400, 401, 404, 409),
        status=201,
        with_key=True,
    )
    def post(self, request: Request, pk: UUID) -> Response:
        address = AddressData(**data_of(request, AddressDataSerializer))
        added = add_address(context_of(request), customer_id=pk, address=address)
        return Response(AddedSerializer({"id": added}).data, status=201)
