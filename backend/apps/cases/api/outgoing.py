"""What the team sees. Never for the customer: these answers hold notes and other customers."""

from typing import Any

from rest_framework import serializers

from apps.cases.domain.progress import CaseKind, CaseSource, CaseState, GateRule, Outcome
from apps.cases.domain.screen import CaseLayout, CaseWhose
from core.api.fields import amount, one_of
from core.domain.lines import BusinessLine


class CaseCustomerSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    name = serializers.CharField()


class CaseRowSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    version = serializers.IntegerField()
    number = serializers.CharField()
    title = serializers.CharField()
    line = one_of(BusinessLine)
    kind = one_of(CaseKind)
    stage_id = serializers.UUIDField()
    state = one_of(CaseState)
    customer = CaseCustomerSerializer(allow_null=True)
    # Empty until somebody takes the case.
    owner_id = serializers.UUIDField(allow_null=True)
    owner_name = serializers.CharField()
    next_step = serializers.CharField()
    next_step_at = serializers.DateTimeField(allow_null=True)
    answer_by = serializers.DateTimeField()
    answered_at = serializers.DateTimeField(allow_null=True)
    estimated_net = amount(allow_null=True)


class CasePageSerializer(serializers.Serializer[Any]):
    rows = CaseRowSerializer(many=True)
    has_more = serializers.BooleanField()


class CaseSerializer(serializers.Serializer[Any]):
    row = CaseRowSerializer()
    description = serializers.CharField()
    source = one_of(CaseSource)  # type: ignore[assignment]  # why: the name of the field shadows `Field.source`, unused here
    confirmed = serializers.ListField(child=one_of(GateRule))
    has_hidden_customer = serializers.BooleanField()
    reported_at = serializers.DateTimeField()
    closed_at = serializers.DateTimeField(allow_null=True)
    reason = serializers.CharField()
    why = serializers.CharField()
    may_give = serializers.BooleanField()


class GateSerializer(serializers.Serializer[Any]):
    rule = one_of(GateRule)
    message = serializers.CharField()
    is_confirmed_by_person = serializers.BooleanField()


class StageSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    name = serializers.CharField()
    is_final = serializers.BooleanField()
    gates = GateSerializer(many=True)


class ProcessSerializer(serializers.Serializer[Any]):
    line = one_of(BusinessLine)
    kind = one_of(CaseKind)
    name = serializers.CharField()
    stages = StageSerializer(many=True)


class ReasonSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    outcome = one_of(Outcome)
    name = serializers.CharField()


class CaseChoicesSerializer(serializers.Serializer[Any]):
    processes = ProcessSerializer(many=True)
    reasons = ReasonSerializer(many=True)


class CaseOwnerOnListSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    name = serializers.CharField()
    lines = serializers.ListField(child=one_of(BusinessLine))


class CaseOwnersSerializer(serializers.Serializer[Any]):
    owners = CaseOwnerOnListSerializer(many=True)


class SavedViewSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    name = serializers.CharField()
    layout = one_of(CaseLayout)
    line = one_of(BusinessLine, allow_null=True)
    whose = one_of(CaseWhose)
    state = one_of(CaseState)


class SavedViewsSerializer(serializers.Serializer[Any]):
    views = SavedViewSerializer(many=True)
