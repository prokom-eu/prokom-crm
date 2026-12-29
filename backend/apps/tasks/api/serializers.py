from typing import Any

from rest_framework import serializers

from apps.tasks.application.writing import LONGEST_COMMENT, LONGEST_LINE, MOST_MENTIONED
from apps.tasks.domain.kinds import Origin
from core.api.fields import MomentField, UniqueList, one_of
from core.api.serializers import StrictSerializer


class AboutSerializer(StrictSerializer):
    """What a task or a promise is about. Exactly one of the two fields."""

    case_id = serializers.UUIDField(required=False)
    customer_id = serializers.UUIDField(required=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if len(attrs) != 1:
            raise serializers.ValidationError(["Wskaż sprawę albo klienta."])
        return attrs


class TaskDataSerializer(StrictSerializer):
    title = serializers.CharField(max_length=LONGEST_LINE)
    assignee_id = serializers.UUIDField()
    due_at = MomentField()


class NewTaskSerializer(StrictSerializer):
    task = TaskDataSerializer()
    about = AboutSerializer(required=False, allow_null=True)


class ChangedTaskSerializer(StrictSerializer):
    # The version that the person had on the screen.
    version = serializers.IntegerField(min_value=1)
    task = TaskDataSerializer()


class PromiseDataSerializer(StrictSerializer):
    text = serializers.CharField(max_length=LONGEST_LINE)
    promised_by = serializers.UUIDField()
    due_at = MomentField()
    contact_id = serializers.UUIDField(required=False, allow_null=True)


class NewPromiseSerializer(StrictSerializer):
    promise = PromiseDataSerializer()
    about = AboutSerializer()


class NewCommentSerializer(StrictSerializer):
    text = serializers.CharField(max_length=LONGEST_COMMENT)
    mentioned = UniqueList(child=serializers.UUIDField(), required=False, max_length=MOST_MENTIONED)


class NamedCaseSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    number = serializers.CharField()
    title = serializers.CharField()


class NamedCustomerSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    name = serializers.CharField()


class TaskSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    version = serializers.IntegerField()
    title = serializers.CharField()
    assignee_id = serializers.UUIDField()
    assignee_name = serializers.CharField()
    due_at = serializers.DateTimeField()
    done_at = serializers.DateTimeField(allow_null=True)
    origin = one_of(Origin)
    case = NamedCaseSerializer(allow_null=True)
    customer = NamedCustomerSerializer(allow_null=True)
    has_hidden_customer = serializers.BooleanField()


class PromiseSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    text = serializers.CharField()
    promised_by = serializers.UUIDField()
    promised_by_name = serializers.CharField()
    due_at = serializers.DateTimeField()
    kept_at = serializers.DateTimeField(allow_null=True)
    # The person on the side of the customer, from the card of the customer.
    contact_id = serializers.UUIDField(allow_null=True)
    case = NamedCaseSerializer(allow_null=True)
    customer = NamedCustomerSerializer(allow_null=True)
    has_hidden_customer = serializers.BooleanField()


class CommentSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    author_id = serializers.UUIDField()
    author_name = serializers.CharField()
    text = serializers.CharField()
    created_at = serializers.DateTimeField()


class MyWorkSerializer(serializers.Serializer[Any]):
    tasks = TaskSerializer(many=True)
    broken_promises = PromiseSerializer(many=True)
    has_more = serializers.BooleanField()


class CaseWorkSerializer(serializers.Serializer[Any]):
    tasks = TaskSerializer(many=True)
    promises = PromiseSerializer(many=True)
    has_more = serializers.BooleanField()


class CommentPageSerializer(serializers.Serializer[Any]):
    comments = CommentSerializer(many=True)
    has_more = serializers.BooleanField()


class BeforeSerializer(StrictSerializer):
    before = serializers.UUIDField(required=False)
