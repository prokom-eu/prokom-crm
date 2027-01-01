"""What the team sees. Never for the customer: these answers may hold costs and notes.

A person without the right to costs gets an answer without these fields, not with empty ones.
"""

from typing import Any

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.offers.api.incoming import LineWrittenSerializer
from apps.offers.domain.approval import Change, Decision, WithoutReason
from apps.offers.domain.content import Block, Layout, LineKind
from apps.offers.domain.countdown import Step
from apps.offers.domain.mailing import WhyNotMailed
from apps.offers.domain.pricing import Basis, LineWarning
from apps.offers.domain.states import OfferKind, OfferState
from apps.offers.domain.team import Part
from core.api.fields import ExactField, amount, one_of
from core.api.serializers import ProblemSerializer
from core.domain.lines import BusinessLine


def _quantity() -> ExactField:
    return ExactField(max_digits=9, decimal_places=3, normalize_output=True, allow_null=True)


def _percent(**options: Any) -> ExactField:
    return ExactField(max_digits=20, decimal_places=2, **options)


class _LeavesOut(serializers.Serializer[Any]):
    """Does not even name the field that the person may not see."""

    hidden: tuple[str, ...] = ()

    def to_representation(self, instance: Any) -> dict[str, Any]:
        shown = super().to_representation(instance)
        for name in self.hidden:
            if shown[name] is None:
                del shown[name]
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
    hidden = ("costs", "warnings")

    # Empty in a preview, for a line that is not saved yet.
    id = serializers.UUIDField(allow_null=True)
    # Sent back when somebody saves only this line.
    version = serializers.IntegerField()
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
    # Without amounts, for a person without costs, while the owner of the company has the offer.
    warnings = serializers.ListField(child=one_of(LineWarning), required=False)


class RateSumSerializer(serializers.Serializer[Any]):
    vat_rate = serializers.CharField()
    net = amount()
    vat = amount()
    gross = amount()


class OfferVariantSerializer(_LeavesOut):
    hidden = ("profit",)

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
    cheaper_way = serializers.CharField()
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
    hidden = ("profit",)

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
    # Empty: it waits for whoever takes it.
    lead_id = serializers.UUIDField(allow_null=True)
    lead_name = serializers.CharField(allow_null=True)
    basis = one_of(Basis)
    # Empty for a comparison, which has no common sum.
    net = amount(allow_null=True)
    gross = amount(allow_null=True)
    # Missing also for a comparison.
    profit = ProfitSerializer(required=False)
    version_number = serializers.IntegerField()
    valid_until = serializers.DateField()
    # Until when the customer waits; empty for a quick offer. Exact: the customer named the hour.
    answer_due_at = serializers.DateTimeField(allow_null=True)
    answer_due_is_exact = serializers.BooleanField()
    created_at = serializers.DateTimeField()


class MemberSerializer(serializers.Serializer[Any]):
    person_id = serializers.UUIDField()
    name = serializers.CharField()
    part = one_of(Part)


class OfferCommentSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    author_id = serializers.UUIDField()
    author_name = serializers.CharField()
    text = serializers.CharField()
    line_id = serializers.UUIDField(allow_null=True)
    created_at = serializers.DateTimeField()


class OfferCommentPageSerializer(serializers.Serializer[Any]):
    rows = OfferCommentSerializer(many=True)
    has_more = serializers.BooleanField()


class OfferPageSerializer(serializers.Serializer[Any]):
    rows = OfferRowSerializer(many=True)
    has_more = serializers.BooleanField()


class ApprovalSerializer(serializers.Serializer[Any]):
    asked_by_name = serializers.CharField()
    asked_at = serializers.DateTimeField()
    # Empty while the offer waits.
    decision = one_of(Decision, allow_null=True)
    decided_by_name = serializers.CharField(allow_null=True)
    decided_at = serializers.DateTimeField(allow_null=True)
    as_deputy = serializers.BooleanField()
    note = serializers.CharField()
    opened_by_name = serializers.CharField(allow_null=True)
    opened_at = serializers.DateTimeField(allow_null=True)
    # How far the countdown to `answer_due_at` has come.
    step = one_of(Step)
    # A later change, after which the approval no longer counts.
    undone_by_name = serializers.CharField(allow_null=True)
    undone_at = serializers.DateTimeField(allow_null=True)
    changed = serializers.ListField(child=one_of(Change))


class UnapprovedSerializer(serializers.Serializer[Any]):
    number = serializers.IntegerField()
    reason = one_of(WithoutReason)
    words = serializers.CharField()
    sent_by_name = serializers.CharField()
    sent_at = serializers.DateTimeField()
    answer_due_at = serializers.DateTimeField(allow_null=True)
    seen_by_name = serializers.CharField(allow_null=True)
    seen_at = serializers.DateTimeField(allow_null=True)


class SentWithoutOwnerSerializer(serializers.Serializer[Any]):
    offer = OfferRowSerializer()
    unapproved = UnapprovedSerializer()


class DeputySerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    person_id = serializers.UUIDField()
    person_name = serializers.CharField()
    first_day = serializers.DateField()
    last_day = serializers.DateField()
    set_by_name = serializers.CharField()


class DeputyDecisionSerializer(serializers.Serializer[Any]):
    offer = OfferRowSerializer()
    approval = ApprovalSerializer()


class OfferSerializer(serializers.Serializer[Any]):
    row = OfferRowSerializer()
    content = OfferVersionSerializer()
    accepted_variant_id = serializers.UUIDField(allow_null=True)
    # What the customer said when they last refused.
    rejected_because = serializers.CharField()
    # The case has another customer than the offer; somebody has to decide whose it is.
    customer_changed = serializers.BooleanField()
    # Whoever leads comes first.
    members = MemberSerializer(many=True)
    # The last question about the newest version; empty when nobody has asked yet.
    approval = ApprovalSerializer(allow_null=True)
    # Filled in when the newest version has gone out without the owner of the company.
    unapproved = UnapprovedSerializer(allow_null=True)
    # May this person decide today?
    may_approve = serializers.BooleanField()


class LinkSerializer(serializers.Serializer[Any]):
    address = serializers.CharField()


class OfferMailSerializer(serializers.Serializer[Any]):
    to = serializers.CharField()
    asked_by_name = serializers.CharField(source="asked_by.full_name")
    asked_at = serializers.DateTimeField()
    # Both empty while it waits.
    went_out_at = serializers.DateTimeField(allow_null=True)
    failed_at = serializers.DateTimeField(allow_null=True)
    failed_because = serializers.SerializerMethodField()

    @extend_schema_field(serializers.ChoiceField(choices=[*WhyNotMailed], allow_null=True))
    def get_failed_because(self, mail: Any) -> str | None:
        return mail.failed_because or None


class MailDraftSerializer(serializers.Serializer[Any]):
    """The link is not here: the system adds it while sending, and whoever copies takes it from
    `/link`, which leaves a trace.
    """

    # Empty when nobody at the customer has an address, or this person may not see them.
    to = serializers.CharField()
    subject = serializers.CharField()
    text = serializers.CharField()
    may_send = serializers.BooleanField()
    earlier = OfferMailSerializer(many=True)


class OfferProblemSerializer(ProblemSerializer):
    # What is saved now, when somebody else was first.
    current = OfferSerializer(required=False)


class OfferLineProblemSerializer(OfferProblemSerializer):
    """Both values, so the person chooses which one stays."""

    # Empty when somebody has taken the line off.
    current_line = OfferLineSerializer(required=False, allow_null=True)
    # What this person has sent; missing when they were taking the line off.
    written_line = LineWrittenSerializer(required=False)
