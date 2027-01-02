"""What the screen sends. Rules of the domain are checked by the domain."""

from typing import Any

from rest_framework import serializers

from apps.offers.application.commands import LONGEST_COMMENT, LONGEST_REMARK, LONGEST_WHY
from apps.offers.application.content import (
    LONGEST_CHEAPER_WAY,
    LONGEST_DESCRIPTION,
    LONGEST_NAME,
    LONGEST_NOTE,
    LONGEST_PAGE_TEXT,
    LONGEST_SUPPLIER,
    LONGEST_UNIT,
    LONGEST_VARIANT,
    MOST_LINES,
)
from apps.offers.application.dto import CostsData, LineData, VariantData, VersionData
from apps.offers.application.mailing import LONGEST_SUBJECT
from apps.offers.application.rules import LONGEST_MAIL
from apps.offers.domain.approval import WithoutReason
from apps.offers.domain.content import MOST_VARIANTS, Block, Layout, LineKind
from apps.offers.domain.pricing import Basis
from apps.offers.domain.states import OfferKind, OfferState
from core.api.fields import ExactField, UniqueList, amount, one_of, optional_text
from core.api.serializers import StrictSerializer
from core.domain.lines import BusinessLine
from core.domain.money import Money

_LONGEST_SEARCH = 40


def _text(longest: int) -> serializers.CharField:
    """Has to come, also empty: left out by mistake, it would clear what somebody has written."""
    return serializers.CharField(allow_blank=True, max_length=longest)


class CostsWrittenSerializer(StrictSerializer):
    purchase_net = amount(allow_null=True)
    supplier = _text(LONGEST_SUPPLIER)
    valid_to = serializers.DateField(allow_null=True)
    note = _text(LONGEST_NOTE)
    # Somebody has just asked about the price, also when it is still the same.
    is_checked = serializers.BooleanField(required=False)


class LineWrittenSerializer(StrictSerializer):
    # Of a line that the offer already has.
    id = serializers.UUIDField(required=False, allow_null=True)
    # Of a new one, copied from the catalog.
    catalog_id = serializers.UUIDField(required=False, allow_null=True)
    kind = one_of(LineKind)
    name = _text(LONGEST_NAME)
    description = _text(LONGEST_DESCRIPTION)
    unit = _text(LONGEST_UNIT)
    vat_rate = _text(4)
    # These three are empty only for a text; the price also for a service from the price list.
    quantity = ExactField(max_digits=9, decimal_places=3, allow_null=True)
    unit_price = amount(allow_null=True)
    entered_as = one_of(Basis, allow_null=True)
    discount_percent = ExactField(max_digits=5, decimal_places=2)
    # Left out: the costs stay as they are. Refused from a person who may not see them.
    costs = CostsWrittenSerializer(required=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        needed = () if attrs["kind"] == LineKind.TEXT else ("quantity", "entered_as")
        if missing := [name for name in needed if attrs[name] is None]:
            raise serializers.ValidationError({name: ["Uzupełnij to pole."] for name in missing})
        return attrs


class VariantWrittenSerializer(StrictSerializer):
    name = _text(LONGEST_VARIANT)
    lines = serializers.ListField(child=LineWrittenSerializer(), max_length=MOST_LINES)


class ContentWrittenSerializer(StrictSerializer):
    """Everything that the offer says, also what stays the same."""

    layout = one_of(Layout)
    basis = one_of(Basis)
    issuer_id = serializers.UUIDField()
    valid_until = serializers.DateField()
    # Those that are turned on.
    blocks = UniqueList(child=one_of(Block))
    intro = _text(LONGEST_PAGE_TEXT)
    terms = _text(LONGEST_PAGE_TEXT)
    cheaper_way = _text(LONGEST_CHEAPER_WAY)
    variants = serializers.ListField(
        child=VariantWrittenSerializer(), allow_empty=False, max_length=MOST_VARIANTS
    )


class ChangedOfferSerializer(StrictSerializer):
    # The version that the person had on the screen: `row.version`.
    version = serializers.IntegerField(min_value=1)
    content = ContentWrittenSerializer()
    # The case has got another customer, and the person says that the offer is now for them.
    takes_customer_of_case = serializers.BooleanField(required=False)


class NewOfferSerializer(StrictSerializer):
    case_id = serializers.UUIDField()
    kind = one_of(OfferKind)
    # Nobody leads it yet, so a colleague may take it.
    is_to_take = serializers.BooleanField(required=False)


class SavedLineSerializer(StrictSerializer):
    # Of the line, not of the offer.
    line_version = serializers.IntegerField(min_value=1)
    line = LineWrittenSerializer()


class AddedLineSerializer(StrictSerializer):
    variant_id = serializers.UUIDField()
    line = LineWrittenSerializer()


class RemovedLineSerializer(StrictSerializer):
    line_id = serializers.UUIDField()
    line_version = serializers.IntegerField(min_value=1)


class HandedOverSerializer(StrictSerializer):
    person_id = serializers.UUIDField()


class CommentWrittenSerializer(StrictSerializer):
    text = serializers.CharField(max_length=LONGEST_COMMENT)
    line_id = serializers.UUIDField(required=False, allow_null=True)


class CommentsReadSerializer(StrictSerializer):
    # The oldest one that the screen already has.
    before = serializers.UUIDField(required=False)


class OfferChangeSerializer(StrictSerializer):
    # The version that the person had on the screen: `row.version`.
    version = serializers.IntegerField(min_value=1)


class MailWrittenSerializer(StrictSerializer):
    to = serializers.EmailField()
    subject = serializers.CharField(max_length=LONGEST_SUBJECT)
    text = serializers.CharField(max_length=LONGEST_MAIL)


class OfferSendingSerializer(OfferChangeSerializer):
    # Left out: the person sends the offer in their own way.
    mail = MailWrittenSerializer(required=False)


class AcceptedSerializer(OfferChangeSerializer):
    # One of the reasons of a won case, for the case.
    reason_id = serializers.UUIDField()
    # Needed for a comparison: which one the customer takes.
    variant_id = serializers.UUIDField(required=False, allow_null=True)
    why = optional_text(LONGEST_WHY)


class RejectedSerializer(OfferChangeSerializer):
    why = optional_text(LONGEST_WHY)


class ReturnedSerializer(OfferChangeSerializer):
    # What has to be corrected.
    note = serializers.CharField(max_length=LONGEST_REMARK)


class SentUnapprovedSerializer(OfferSendingSerializer):
    reason = one_of(WithoutReason)
    # Needed only with a reason that is not on the list.
    words = optional_text(LONGEST_WHY)


class SeenUnapprovedSerializer(StrictSerializer):
    # The version that went out.
    number = serializers.IntegerField(min_value=1)


class AnswerDueSerializer(StrictSerializer):
    # The hour that the customer has given.
    answer_due_at = serializers.DateTimeField()


class NewDeputySerializer(StrictSerializer):
    person_id = serializers.UUIDField()
    # The last day on which this person approves.
    last_day = serializers.DateField()


class CopiedSerializer(StrictSerializer):
    case_id = serializers.UUIDField()


class OfferSearchSerializer(StrictSerializer):
    state = one_of(OfferState, required=False)
    kind = one_of(OfferKind, required=False)
    line = one_of(BusinessLine, required=False)
    case_id = serializers.UUIDField(required=False)
    # A part of the number.
    text = optional_text(_LONGEST_SEARCH)
    # The last offer that the screen already has.
    after = serializers.UUIDField(required=False)


def content_of(given: dict[str, Any]) -> VersionData:
    variants = tuple(
        VariantData(name=one["name"], lines=tuple(map(line_of, one["lines"])))
        for one in given["variants"]
    )
    return VersionData(**{**given, "blocks": frozenset(given["blocks"]), "variants": variants})


def line_of(given: dict[str, Any]) -> LineData:
    # An empty amount of a text gives way to the usual one, which nobody reads.
    written = {name: value for name, value in given.items() if value is not None}
    if "unit_price" in written:
        written["unit_price"] = Money(written["unit_price"])
    if "costs" in written:
        written["costs"] = _costs(written["costs"])
    return LineData(**written)


def _costs(given: dict[str, Any]) -> CostsData:
    net = given["purchase_net"]
    return CostsData(**{**given, "purchase_net": None if net is None else Money(net)})
