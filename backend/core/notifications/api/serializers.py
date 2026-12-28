from typing import Any

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from core.api.serializers import StrictSerializer
from core.domain.ids import ObjectRef
from core.notifications.models import Notification

MOST_AT_ONCE = 100


class SubjectSerializer(serializers.Serializer[ObjectRef]):
    kind = serializers.CharField()
    id = serializers.UUIDField()


class NotificationSerializer(serializers.Serializer[Notification]):
    id = serializers.UUIDField()
    text = serializers.CharField()
    subject = serializers.SerializerMethodField()
    created_at = serializers.DateTimeField()
    is_read = serializers.SerializerMethodField()

    @extend_schema_field(SubjectSerializer(allow_null=True))
    def get_subject(self, message: Notification) -> dict[str, Any] | None:
        if message.subject_id is None:
            return None
        return {"kind": message.subject_kind, "id": str(message.subject_id)}

    def get_is_read(self, message: Notification) -> bool:
        return message.read_at is not None


class InboxSerializer(serializers.Serializer[dict[str, Any]]):
    unread = serializers.IntegerField()
    items = NotificationSerializer(many=True)


class ReadSerializer(StrictSerializer):
    ids = serializers.ListField(
        child=serializers.UUIDField(), allow_empty=False, max_length=MOST_AT_ONCE
    )


class UnreadSerializer(serializers.Serializer[dict[str, int]]):
    unread = serializers.IntegerField()
