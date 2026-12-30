"""What the team sees. A person without the right to costs gets an answer without these fields."""

from typing import Any

from rest_framework import serializers

from apps.catalog.application.dto import ProductCard, ServiceOnDay
from apps.catalog.domain.kinds import PriceSource
from core.api.fields import amount, one_of, quantity
from core.domain.lines import BusinessLine


class ParameterShownSerializer(serializers.Serializer[Any]):
    name = serializers.CharField()
    value = serializers.CharField()


class ProductRowSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    name = serializers.CharField()
    brand = serializers.CharField()
    maker_symbol = serializers.CharField()
    ean = serializers.CharField()
    ean_is_valid = serializers.BooleanField()
    category = serializers.CharField()
    unit = serializers.CharField()
    vat_rate = serializers.CharField()


class ProductPageSerializer(serializers.Serializer[Any]):
    rows = ProductRowSerializer(many=True)
    has_more = serializers.BooleanField()


class PurchasePriceSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    net = amount(source="net.amount")
    currency = serializers.CharField(source="net.currency")
    supplier = serializers.CharField()
    source = one_of(PriceSource)  # type: ignore[assignment]  # why: the name of the field shadows `Field.source`, unused here
    valid_from = serializers.DateField()
    valid_to = serializers.DateField(allow_null=True)


class ProductSerializer(ProductRowSerializer):
    version = serializers.IntegerField()
    parameters = ParameterShownSerializer(many=True)


class ProductWithPricesSerializer(ProductSerializer):
    # The newest first. Missing for a person who may not see costs.
    prices = PurchasePriceSerializer(many=True, required=False)
    # The price that counts today; it need not be the newest.
    current_price_id = serializers.UUIDField(required=False, allow_null=True)


class ServiceSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    version = serializers.IntegerField()
    name = serializers.CharField()
    description = serializers.CharField()
    line = one_of(BusinessLine, allow_null=True)
    unit = serializers.CharField()
    vat_rate = serializers.CharField()
    net = amount(source="net.amount")
    minutes = serializers.IntegerField()
    is_example = serializers.BooleanField()
    valid_from = serializers.DateField()


class ServiceWithCostSerializer(ServiceSerializer):
    # Missing for a person who may not see costs.
    cost_net = amount(source="cost_net.amount", required=False)


class ServicesSerializer(serializers.Serializer[Any]):
    services = ServiceWithCostSerializer(many=True)


class BundleItemShownSerializer(serializers.Serializer[Any]):
    product_id = serializers.UUIDField(allow_null=True)
    service_id = serializers.UUIDField(allow_null=True)
    name = serializers.CharField()
    unit = serializers.CharField()
    quantity = quantity()


class BundleShownSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    version = serializers.IntegerField()
    name = serializers.CharField()
    items = BundleItemShownSerializer(many=True)


class BundlesSerializer(serializers.Serializer[Any]):
    bundles = BundleShownSerializer(many=True)


class ImportedSerializer(serializers.Serializer[Any]):
    added = serializers.IntegerField()
    skipped = serializers.IntegerField()
    wrong_eans = serializers.IntegerField()


def product_answer(card: ProductCard) -> dict[str, Any]:
    kind = ProductSerializer if card.prices is None else ProductWithPricesSerializer
    return kind(card).data


def service_answer(service: ServiceOnDay) -> dict[str, Any]:
    kind = ServiceSerializer if service.cost_net is None else ServiceWithCostSerializer
    return kind(service).data
