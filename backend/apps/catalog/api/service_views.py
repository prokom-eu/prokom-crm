"""The price list of services, and bundles of things and work."""

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.api.incoming import (
    BundleSerializer,
    ChangedBundleSerializer,
    ChangedServiceSerializer,
    NewRateSerializer,
    NewServiceSerializer,
    ServicesAskedSerializer,
    items_of,
    rate_of,
)
from apps.catalog.api.outgoing import (
    BundlesSerializer,
    ServicesSerializer,
    service_answer,
)
from apps.catalog.application.commands import (
    add_bundle,
    add_service,
    change_bundle,
    change_service,
    set_rate,
)
from apps.catalog.application.dto import ServiceData
from apps.catalog.application.queries import bundle_list, service_list
from apps.catalog.permissions import CATALOG_EDIT, CATALOG_SET_RATES, CATALOG_VIEW
from core.actions.api.context import context_of
from core.api.serializers import AddedSerializer
from core.auth.api.base import clock, data_of, documented, own_account
from core.calendar.business_calendar import company_day
from core.permissions.api.permissions import RequirePermission
from core.permissions.application.access import require_permission


class ServicesView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CATALOG_VIEW

    @extend_schema(parameters=[ServicesAskedSerializer])
    @documented("catalog_services", ServicesSerializer, problems=(400, 401, 403, 404))
    def get(self, request: Request) -> Response:
        asked = ServicesAskedSerializer(data=request.query_params.dict())
        asked.is_valid(raise_exception=True)
        day = asked.validated_data.get("day") or company_day(clock.now())
        services = service_list(
            own_account(request), day=day, line=asked.validated_data.get("line")
        )
        return Response({"services": [service_answer(one) for one in services]})

    @documented(
        "catalog_service_add",
        AddedSerializer,
        body=NewServiceSerializer,
        problems=(400, 401, 404, 409),
        status=201,
        with_key=True,
    )
    def post(self, request: Request) -> Response:
        # why: as in `product_views`, a refusal comes before the mistakes in the form.
        require_permission(own_account(request), CATALOG_SET_RATES)
        given = data_of(request, NewServiceSerializer)
        service = ServiceData(**given["service"])
        added = add_service(context_of(request), service=service, rate=rate_of(given["rate"]))
        return Response(AddedSerializer({"id": added}).data, status=201)


class ServiceView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CATALOG_SET_RATES

    @documented(
        "catalog_service_change",
        None,
        body=ChangedServiceSerializer,
        problems=(400, 401, 404, 409),
        status=204,
    )
    def put(self, request: Request, pk: UUID) -> Response:
        given = data_of(request, ChangedServiceSerializer)
        change_service(
            context_of(request),
            service_id=pk,
            version=given["version"],
            service=ServiceData(**given["service"]),
        )
        return Response(status=204)


class ServiceRatesView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CATALOG_SET_RATES

    @documented(
        "catalog_rate_set",
        AddedSerializer,
        body=NewRateSerializer,
        problems=(400, 401, 404, 409),
        status=201,
        with_key=True,
    )
    def post(self, request: Request, pk: UUID) -> Response:
        """A new rate from a day; the earlier ones stay."""
        given = data_of(request, NewRateSerializer)
        added = set_rate(
            context_of(request),
            service_id=pk,
            rate=rate_of(given["rate"]),
            valid_from=given["valid_from"],
        )
        return Response(AddedSerializer({"id": added}).data, status=201)


class BundlesView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CATALOG_VIEW

    @documented("catalog_bundles", BundlesSerializer, problems=(401, 403, 404))
    def get(self, request: Request) -> Response:
        bundles = bundle_list(own_account(request))
        return Response(BundlesSerializer({"bundles": bundles}).data)

    @documented(
        "catalog_bundle_add",
        AddedSerializer,
        body=BundleSerializer,
        problems=(400, 401, 404, 409),
        status=201,
        with_key=True,
    )
    def post(self, request: Request) -> Response:
        require_permission(own_account(request), CATALOG_EDIT)
        given = data_of(request, BundleSerializer)
        added = add_bundle(context_of(request), name=given["name"], items=items_of(given))
        return Response(AddedSerializer({"id": added}).data, status=201)


class BundleView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CATALOG_EDIT

    @documented(
        "catalog_bundle_change",
        None,
        body=ChangedBundleSerializer,
        problems=(400, 401, 404, 409),
        status=204,
    )
    def put(self, request: Request, pk: UUID) -> Response:
        """The whole bundle as it should be."""
        given = data_of(request, ChangedBundleSerializer)
        change_bundle(
            context_of(request),
            bundle_id=pk,
            version=given["version"],
            name=given["name"],
            items=items_of(given),
        )
        return Response(status=204)
