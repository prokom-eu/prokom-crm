"""Products and their purchase prices.

A view that also shows asks only for the right to look, so a change asks for its right first:
the answer to a person without it is a refusal, not a list of mistakes in the form.
"""

from uuid import UUID

from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.api.incoming import (
    ChangedProductSerializer,
    ImportSerializer,
    PriceSerializer,
    ProductDataSerializer,
    ProductsAskedSerializer,
    price_of,
    product_of,
)
from apps.catalog.api.outgoing import (
    ImportedSerializer,
    ProductPageSerializer,
    ProductWithPricesSerializer,
    product_answer,
)
from apps.catalog.application.commands import (
    add_product,
    add_purchase_price,
    change_product,
    import_products,
)
from apps.catalog.application.dto import ImportedProduct, ProductData
from apps.catalog.application.queries import product_card, product_list
from apps.catalog.permissions import CATALOG_EDIT, CATALOG_VIEW, CATALOG_VIEW_COST
from core.actions.api.context import context_of
from core.api.serializers import AddedSerializer
from core.auth.api.base import clock, data_of, documented, own_account
from core.calendar.business_calendar import company_day
from core.permissions.api.permissions import RequirePermission
from core.permissions.application.access import require_permission


class ProductsView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CATALOG_VIEW

    @extend_schema(parameters=[ProductsAskedSerializer])
    @documented("catalog_products", ProductPageSerializer, problems=(400, 401, 403, 404))
    def get(self, request: Request) -> Response:
        asked = ProductsAskedSerializer(data=request.query_params.dict())
        asked.is_valid(raise_exception=True)
        page = product_list(own_account(request), **asked.validated_data)
        return Response(ProductPageSerializer(page).data)

    @documented(
        "catalog_product_add",
        AddedSerializer,
        body=ProductDataSerializer,
        problems=(400, 401, 404, 409),
        status=201,
        with_key=True,
    )
    def post(self, request: Request) -> Response:
        require_permission(own_account(request), CATALOG_EDIT)
        product = product_of(ProductData, data_of(request, ProductDataSerializer))
        added = add_product(context_of(request), product=product)
        return Response(AddedSerializer({"id": added}).data, status=201)


class ProductView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CATALOG_VIEW

    @documented("catalog_product", ProductWithPricesSerializer, problems=(401, 403, 404))
    def get(self, request: Request, pk: UUID) -> Response:
        card = product_card(own_account(request), pk, day=company_day(clock.now()))
        return Response(product_answer(card))

    @documented(
        "catalog_product_change",
        None,
        body=ChangedProductSerializer,
        problems=(400, 401, 404, 409),
        status=204,
    )
    def put(self, request: Request, pk: UUID) -> Response:
        """The whole product: a text left out is empty."""
        require_permission(own_account(request), CATALOG_EDIT)
        given = data_of(request, ChangedProductSerializer)
        change_product(
            context_of(request),
            product_id=pk,
            version=given["version"],
            product=product_of(ProductData, given["product"]),
        )
        return Response(status=204)


class PurchasePricesView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CATALOG_VIEW_COST

    @documented(
        "catalog_price_add",
        AddedSerializer,
        body=PriceSerializer,
        problems=(400, 401, 404, 409),
        status=201,
        with_key=True,
    )
    def post(self, request: Request, pk: UUID) -> Response:
        require_permission(own_account(request), CATALOG_EDIT)
        price = price_of(data_of(request, PriceSerializer))
        added = add_purchase_price(context_of(request), product_id=pk, price=price)
        return Response(AddedSerializer({"id": added}).data, status=201)


class ImportView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = CATALOG_EDIT

    @documented(
        "catalog_import", ImportedSerializer, body=ImportSerializer, problems=(400, 401, 404)
    )
    def post(self, request: Request) -> Response:
        """The starting catalog. The same file sent again adds nothing."""
        given = data_of(request, ImportSerializer)["products"]
        products = [product_of(ImportedProduct, one) for one in given]
        result = import_products(context_of(request), products=products)
        return Response(ImportedSerializer(result).data)
