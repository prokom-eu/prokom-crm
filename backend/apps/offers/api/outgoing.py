"""What the team sees. Never for the customer: these answers may hold costs and notes.

A person without the right to costs gets an answer without these fields, not with empty ones.
"""

from typing import Any

from rest_framework import serializers

from apps.offers.domain.content import Block, Layout, LineKind
from apps.offers.domain.pricing import Basis, LineWarning
from apps.offers.domain.states import OfferKind, OfferState
from core.api.fields import ExactField, amount, one_of
from core.api.serializers import ProblemSerializer
from core.domain.lines import BusinessLine


def _quantity() -> ExactField:
    return ExactField(max_digits=9, decimal_places=3, normalize_output=True, allow_null=True)


def _percent(**options: Any) -> ExactField:
    return ExactField(max_digits=20, decimal_places=2, **options)


class _LeavesOut(serializers.Serializer[Any]):
    """Does not even name the field that the person may not see."""

    hidden = ""

    def to_representation(self, instance: Any) -> dict[str, Any]:
        shown = super().to_representation(instance)
        if shown[self.hidden] is None:
            del shown[self.hidden]
        return shown


class ProfitSerializer(serializers.Serializer[Any]):
    # Empty when no line has a known cost: unknown is not zero.
    profit = amount(allow_null=True)
    margin_percent = _percent(allow_null=True)
    markup_percent = _percent(allow_null=True)
    # Of the lines with a known cost, so it need not be the net sum of the offer.
    sale_net = amount(allow_null=True)
    cost_net = amount(allow_null=True)
    unknown_lines = serializers.IntegerField()


class CostsSerializer(serializers.Serializer[Any]):
    purchase_net = amount(allow_null=True)
    since = serializers.DateField(allow_null=True)
    valid_to = serializers.DateField(allow_null=True)
    source = serializers.CharField()  # type: ignore[assignment]  # why: the name of the field shadows `Field.source`, unused here
    supplier = serializers.CharField()
    note = serializers.CharField()
    warnings = serializers.ListField(child=one_of(LineWarning))


class LineParameterSerializer(serializers.Serializer[Any]):
    name = serializers.CharField(source="0")
    value = serializers.CharField(source="1")


class OfferLineSerializer(_LeavesOut):
    hidden = "costs"

    # Empty in a preview, for a line that is not saved yet.
    id = serializers.UUIDField(allow_null=True)
    kind = one_of(LineKind)
    catalog_id = serializers.UUIDField(allow_null=True)
    name = serializers.CharField()
    description = serializers.CharField()
    parameters = LineParameterSerializer(many=True)
    unit = serializers.CharField()
    vat_rate = serializers.CharField()
    # The amounts are empty for a text.
    quantity = _quantity()
    unit_price = amount(allow_null=True)
    entered_as = one_of(Basis, allow_null=True)
    discount_percent = _percent()
    unit_net = amount(allow_null=True)
    unit_gross = amount(allow_null=True)
    value = amount(allow_null=True)
    costs = CostsSerializer(required=False)


class RateSumSerializer(serializers.Serializer[Any]):
    vat_rate = serializers.CharField()
    net = amount()
    vat = amount()
    gross = amount()


class OfferVariantSerializer(_LeavesOut):
    hidden = "profit"

    # Empty in a preview.
    id = serializers.UUIDField(allow_null=True)
    name = serializers.CharField()
    lines = OfferLineSerializer(many=True)
    net = amount()
    vat = amount()
    gross = amount()
    by_rate = RateSumSerializer(many=True)
    profit = ProfitSerializer(required=False)


class OfferCustomerSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    name = serializers.CharField()


class OfferVersionSerializer(serializers.Serializer[Any]):
    # Of the version, not of the save.
    number = serializers.IntegerField()
    layout = one_of(Layout)
    basis = one_of(Basis)
    issuer_id = serializers.UUIDField()
    issuer_name = serializers.CharField()
    valid_until = serializers.DateField()
    blocks = serializers.ListField(child=one_of(Block))
    intro = serializers.CharField()
    terms = serializers.CharField()
    # Of a sent version, whoever got it.
    customer = OfferCustomerSerializer(allow_null=True)
    # Empty for a draft.
    sent_at = serializers.DateTimeField(allow_null=True)
    sent_by_name = serializers.CharField(allow_null=True)
    variants = OfferVariantSerializer(many=True)


class OfferCaseSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    number = serializers.CharField()
    title = serializers.CharField()


class OfferRowSerializer(_LeavesOut):
    hidden = "profit"

    id = serializers.UUIDField()
    # Sent back with every change.
    version = serializers.IntegerField()
    number = serializers.CharField()
    kind = one_of(OfferKind)
    line = one_of(BusinessLine)
    state = one_of(OfferState)
    case = OfferCaseSerializer(allow_null=True)
    customer = OfferCustomerSerializer(allow_null=True)
    issuer_id = serializers.UUIDField()
    issuer_name = serializers.CharField()
    # Empty while somebody writes the newest version.
    sent_by_name = serializers.CharField(allow_null=True)
    basis = one_of(Basis)
    # Empty for a comparison, which has no common sum.
    net = amount(allow_null=True)
    gross = amount(allow_null=True)
    # Missing also for a comparison.
    profit = ProfitSerializer(required=False)
    version_number = serializers.IntegerField()
    valid_until = serializers.DateField()
    created_at = serializers.DateTimeField()


class OfferPageSerializer(serializers.Serializer[Any]):
    rows = OfferRowSerializer(many=True)
    has_more = serializers.BooleanField()


class OfferSerializer(serializers.Serializer[Any]):
    row = OfferRowSerializer()
    content = OfferVersionSerializer()
    accepted_variant_id = serializers.UUIDField(allow_null=True)
    # What the customer said when they last refused.
    rejected_because = serializers.CharField()
    # The case has another customer than the offer; somebody has to decide whose it is.
    customer_changed = serializers.BooleanField()


class OfferProblemSerializer(ProblemSerializer):
    # What is saved now, when somebody else was first.
    current = OfferSerializer(required=False)
