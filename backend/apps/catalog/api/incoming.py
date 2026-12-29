"""What the screen sends. Amounts come as texts; the domain checks what they mean."""

from typing import Any

from rest_framework import serializers

from apps.catalog.application.dto import ItemData, Parameter, PriceData, ProductData, RateData
from apps.catalog.domain.kinds import PriceSource
from core.api.fields import amount, one_of, optional_text, quantity
from core.api.serializers import StrictSerializer
from core.domain.lines import BusinessLine
from core.domain.money import Money

_MOST_PARAMETERS = 100
_MOST_ITEMS = 100
_MOST_IMPORTED = 2000
_MOST_MINUTES = 60 * 24 * 30


class ParameterSerializer(StrictSerializer):
    name = serializers.CharField(max_length=100)
    value = serializers.CharField(max_length=500)


class ProductDataSerializer(StrictSerializer):
    name = serializers.CharField(max_length=300)
    vat_rate = serializers.CharField(max_length=4, required=False)
    unit = serializers.CharField(max_length=20, required=False)
    ean = optional_text(40)
    maker_symbol = optional_text(100)
    brand = optional_text(100)
    category = optional_text(100)
    parameters = serializers.ListField(
        child=ParameterSerializer(), required=False, max_length=_MOST_PARAMETERS
    )


class WholeProductSerializer(ProductDataSerializer):
    # why: left out, they would quietly go back to the usual ones.
    vat_rate = serializers.CharField(max_length=4)
    unit = serializers.CharField(max_length=20)


class ChangedProductSerializer(StrictSerializer):
    # The version that the person had on the screen.
    version = serializers.IntegerField(min_value=1)
    product = WholeProductSerializer()


class ImportedProductSerializer(ProductDataSerializer):
    # The number of the product in the file.
    key = serializers.CharField(max_length=100)


class ImportSerializer(StrictSerializer):
    products = serializers.ListField(
        child=ImportedProductSerializer(), allow_empty=False, max_length=_MOST_IMPORTED
    )


class ProductsAskedSerializer(StrictSerializer):
    text = optional_text(100)
    # The last product that the screen already has.
    after = serializers.UUIDField(required=False)


class PriceSerializer(StrictSerializer):
    net = amount()
    currency = serializers.RegexField(r"^[A-Z]{3}$", required=False)
    source = one_of(PriceSource)  # type: ignore[assignment]  # why: the name of the field shadows `Field.source`, unused here
    supplier = optional_text(100)
    valid_from = serializers.DateField()
    valid_to = serializers.DateField(required=False, allow_null=True)


class RateSerializer(StrictSerializer):
    net = amount()
    cost_net = amount()
    minutes = serializers.IntegerField(min_value=0, max_value=_MOST_MINUTES)
    is_example = serializers.BooleanField(required=False)


class NewRateSerializer(StrictSerializer):
    valid_from = serializers.DateField()
    rate = RateSerializer()


class ServiceDataSerializer(StrictSerializer):
    name = serializers.CharField(max_length=200)
    unit = serializers.CharField(max_length=20)
    description = optional_text(300)
    # Empty for every line.
    line = one_of(BusinessLine, required=False, allow_null=True)
    vat_rate = serializers.CharField(max_length=4, required=False)


class NewServiceSerializer(StrictSerializer):
    service = ServiceDataSerializer()
    rate = RateSerializer()


class WholeServiceSerializer(ServiceDataSerializer):
    # why: as in `WholeProductSerializer`.
    vat_rate = serializers.CharField(max_length=4)


class ChangedServiceSerializer(StrictSerializer):
    version = serializers.IntegerField(min_value=1)
    service = WholeServiceSerializer()


class ServicesAskedSerializer(StrictSerializer):
    line = one_of(BusinessLine, required=False)
    # Without it, today.
    day = serializers.DateField(required=False)


class BundleItemSerializer(StrictSerializer):
    product_id = serializers.UUIDField(required=False, allow_null=True)
    service_id = serializers.UUIDField(required=False, allow_null=True)
    quantity = quantity()


class BundleSerializer(StrictSerializer):
    name = serializers.CharField(max_length=200)
    items = serializers.ListField(
        child=BundleItemSerializer(), allow_empty=False, max_length=_MOST_ITEMS
    )


class ChangedBundleSerializer(BundleSerializer):
    version = serializers.IntegerField(min_value=1)


def product_of[Data: ProductData](kind: type[Data], given: dict[str, Any]) -> Data:
    parameters = tuple(Parameter(**one) for one in given.get("parameters", ()))
    return kind(**{**given, "parameters": parameters})


def price_of(given: dict[str, Any]) -> PriceData:
    rest = {name: value for name, value in given.items() if name not in {"net", "currency"}}
    return PriceData(net=Money(given["net"], given.get("currency", "PLN")), **rest)


def rate_of(given: dict[str, Any]) -> RateData:
    return RateData(**{**given, "net": Money(given["net"]), "cost_net": Money(given["cost_net"])})


def items_of(given: dict[str, Any]) -> list[ItemData]:
    return [ItemData(**one) for one in given["items"]]
