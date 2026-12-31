"""What the screen of the day gets. No amounts at all, whoever asks (docs/06 §5)."""

from typing import Any

from rest_framework import serializers

from apps.cases.application.kinds import CaseKind
from apps.today.application.dto import ItemKind
from apps.today.domain.urgency import Situation
from core.api.fields import one_of
from core.domain.lines import BusinessLine


class DayCaseSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    number = serializers.CharField()
    title = serializers.CharField()


class DayCustomerSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    name = serializers.CharField()


class DayProgressSerializer(serializers.Serializer[Any]):
    version = serializers.IntegerField()
    line = one_of(BusinessLine)
    kind = one_of(CaseKind)
    stage_id = serializers.UUIDField()
    is_answered = serializers.BooleanField()


class DayItemSerializer(serializers.Serializer[Any]):
    kind = one_of(ItemKind, source="thing.kind")
    id = serializers.UUIDField(source="thing.id")
    title = serializers.CharField(source="thing.title")
    step = serializers.CharField(source="thing.step")
    situation = one_of(Situation)
    until = serializers.DateTimeField()
    needs_reaction = serializers.BooleanField()
    person_id = serializers.UUIDField(source="thing.person_id", allow_null=True)
    person_name = serializers.CharField(source="thing.person_name")
    customer = DayCustomerSerializer(source="thing.customer", allow_null=True)
    has_hidden_customer = serializers.BooleanField(source="thing.has_hidden_customer")
    phone = serializers.CharField(source="thing.phone")
    case = DayCaseSerializer(source="thing.case", allow_null=True)
    progress = DayProgressSerializer(source="thing.progress", allow_null=True)


class DayReactionSerializer(serializers.Serializer[Any]):
    answers = serializers.IntegerField()
    promises = serializers.IntegerField()
    drafts = serializers.IntegerField()


class DoneItemSerializer(serializers.Serializer[Any]):
    kind = one_of(ItemKind)
    id = serializers.UUIDField()
    title = serializers.CharField()
    case_id = serializers.UUIDField(allow_null=True)


class LeftCaseSerializer(serializers.Serializer[Any]):
    case = DayCaseSerializer()
    owner_name = serializers.CharField()


class DaySerializer(serializers.Serializer[Any]):
    items = DayItemSerializer(many=True)
    reaction = DayReactionSerializer()
    done = DoneItemSerializer(many=True)
    left_alone = LeftCaseSerializer(many=True)
    has_more = serializers.BooleanField()


class PersonOfDaySerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    name = serializers.CharField()


class PeopleOfDaySerializer(serializers.Serializer[Any]):
    people = PersonOfDaySerializer(many=True)
