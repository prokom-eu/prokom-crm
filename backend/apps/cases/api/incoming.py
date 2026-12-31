"""What the screen sends. Rules of the domain are checked by the domain."""

from rest_framework import serializers

from apps.cases.application.writing import (
    LONGEST_DESCRIPTION,
    LONGEST_STEP,
    LONGEST_TITLE,
    LONGEST_WHY,
)
from apps.cases.domain.progress import CaseKind, CaseSource, CaseState, GateRule, Outcome
from apps.cases.domain.screen import CaseLayout, CaseWhose
from core.api.fields import MomentField, UniqueList, amount, one_of, optional_text
from core.api.serializers import StrictSerializer
from core.domain.lines import BusinessLine

_LONGEST_SEARCH = 100


class CaseDataSerializer(StrictSerializer):
    title = serializers.CharField(max_length=LONGEST_TITLE)
    description = optional_text(LONGEST_DESCRIPTION)
    customer_id = serializers.UUIDField(required=False, allow_null=True)
    # In zlotys, without VAT.
    estimated_net = amount(required=False, allow_null=True, min_value=0)
    source = one_of(CaseSource, required=False)  # type: ignore[assignment]  # why: the name of the field shadows `Field.source`, unused here


class WholeCaseSerializer(CaseDataSerializer):
    """All of it, because a field left out by mistake would clear what somebody has written."""

    description = serializers.CharField(allow_blank=True, max_length=LONGEST_DESCRIPTION)
    # Left out: no change. A screen that could not show the customer must not take them away.
    customer_id = serializers.UUIDField(required=False, allow_null=True)
    estimated_net = amount(allow_null=True, min_value=0)
    source = one_of(CaseSource)


class NextStepSerializer(StrictSerializer):
    text = serializers.CharField(max_length=LONGEST_STEP)
    at = MomentField()


class NewCaseSerializer(StrictSerializer):
    line = one_of(BusinessLine)
    kind = one_of(CaseKind)
    case = CaseDataSerializer()
    # Both or neither: without them the case waits for somebody to take it.
    owner_id = serializers.UUIDField(required=False, allow_null=True)
    next_step = NextStepSerializer(required=False, allow_null=True)
    reported_at = MomentField(required=False, allow_null=True)


class ChangedCaseSerializer(StrictSerializer):
    # The version that the person had on the screen.
    version = serializers.IntegerField(min_value=1)
    case = WholeCaseSerializer()


class CaseOwnerSerializer(StrictSerializer):
    owner_id = serializers.UUIDField()


class ChangedStageSerializer(StrictSerializer):
    version = serializers.IntegerField(min_value=1)
    stage_id = serializers.UUIDField()
    # What the person says about the case right now, e.g. that the offer is accepted.
    confirmed = UniqueList(child=one_of(GateRule), required=False)


class ChangedNextStepSerializer(StrictSerializer):
    version = serializers.IntegerField(min_value=1)
    next_step = NextStepSerializer()


class AnswerSerializer(StrictSerializer):
    # Empty: just now.
    answered_at = MomentField(required=False, allow_null=True)


class ClosingSerializer(StrictSerializer):
    version = serializers.IntegerField(min_value=1)
    outcome = one_of(Outcome)
    reason_id = serializers.UUIDField()
    why = optional_text(LONGEST_WHY)


class ReopeningSerializer(StrictSerializer):
    version = serializers.IntegerField(min_value=1)
    next_step = NextStepSerializer()
    owner_id = serializers.UUIDField(required=False, allow_null=True)


class CaseSearchSerializer(StrictSerializer):
    state = one_of(CaseState, required=False)
    line = one_of(BusinessLine, required=False)
    kind = one_of(CaseKind, required=False)
    owner_id = serializers.UUIDField(required=False)
    only_to_take = serializers.BooleanField(required=False)
    customer_id = serializers.UUIDField(required=False)
    text = optional_text(_LONGEST_SEARCH)
    # The last case that the screen already has.
    after = serializers.UUIDField(required=False)


class NewSavedViewSerializer(StrictSerializer):
    """Without the searched text: it is often a name of a person."""

    name = serializers.CharField(max_length=60)
    layout = one_of(CaseLayout)
    # Empty: all the lines that the person has.
    line = one_of(BusinessLine, allow_null=True)
    whose = one_of(CaseWhose)
    state = one_of(CaseState)
