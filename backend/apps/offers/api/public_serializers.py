"""What a customer reads under a link. Every field is named here, and a test keeps the whole list
(`tests/security/test_offer_link.py`). Changing it needs a decision of Krystian (docs/15).
"""

from typing import Any

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.offers.application.links import OpenedOffer
from apps.offers.application.page import Brand
from apps.offers.domain.content import Layout
from apps.offers.domain.pricing import Basis
from core.api.fields import ExactField, amount, one_of


class PublicParameterSerializer(serializers.Serializer[Any]):
    name = serializers.CharField()
    value = serializers.CharField()


class PublicLineSerializer(serializers.Serializer[Any]):
    name = serializers.CharField()
    description = serializers.CharField()
    parameters = serializers.SerializerMethodField()
    unit = serializers.CharField()
    vat_rate = serializers.CharField()
    # Empty for a text. The price is after the discount, in the basis of the offer.
    quantity = ExactField(max_digits=9, decimal_places=3, normalize_output=True, allow_null=True)
    unit_price = amount(allow_null=True)
    discount_percent = ExactField(max_digits=5, decimal_places=2, normalize_output=True)
    value = amount(allow_null=True)

    @extend_schema_field(PublicParameterSerializer(many=True))
    def get_parameters(self, line: Any) -> Any:
        return [{"name": name, "value": value} for name, value in line.parameters]


class PublicVatSerializer(serializers.Serializer[Any]):
    vat_rate = serializers.CharField()
    net = amount()
    vat = amount()
    gross = amount()


class PublicVariantSerializer(serializers.Serializer[Any]):
    name = serializers.CharField()
    lines = PublicLineSerializer(many=True)
    net = amount()
    vat = amount()
    gross = amount()
    by_rate = PublicVatSerializer(many=True)


class PublicCompanySerializer(serializers.Serializer[Any]):
    name = serializers.CharField()
    phone = serializers.CharField()
    email = serializers.CharField()


class PublicOfferSerializer(serializers.Serializer[Any]):
    number = serializers.CharField()
    version = serializers.IntegerField()
    has_newer = serializers.BooleanField()
    is_accepted = serializers.BooleanField()
    brand = one_of(Brand)
    layout = one_of(Layout)
    basis = one_of(Basis)
    valid_until = serializers.DateField()
    intro = serializers.CharField()
    terms = serializers.CharField()
    cheaper_way = serializers.CharField()
    # Only the name: a link may be passed on, and the tax number and the address are on the PDF.
    buyer_name = serializers.CharField()
    issuer_name = serializers.CharField()
    has_summary = serializers.BooleanField()
    has_how_to_order = serializers.BooleanField()
    variants = PublicVariantSerializer(many=True)
    company = PublicCompanySerializer()

    def to_representation(self, opened: OpenedOffer) -> dict[str, Any]:
        page = opened.page
        ours = {
            "has_newer": opened.has_newer,
            "is_accepted": opened.is_accepted,
            "buyer_name": page.buyer.name if page.buyer else "",
        }
        names = {str(name) for name in self.fields} - ours.keys()
        return super().to_representation({name: getattr(page, name) for name in names} | ours)
