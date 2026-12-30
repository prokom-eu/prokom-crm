from datetime import datetime
from typing import Any

from rest_framework import serializers

from apps.bridge.application.commands import LONGEST_NAME
from apps.bridge.domain.batches import KIND
from core.api.serializers import StrictSerializer

_LARGEST_VERSION = 1000
_FIRST_YEAR = 2020


class NewClientSerializer(StrictSerializer):
    name = serializers.CharField(max_length=LONGEST_NAME)


class AddedClientSerializer(serializers.Serializer[dict[str, Any]]):
    id = serializers.UUIDField()


class ClientSerializer(serializers.Serializer[Any]):
    id = serializers.UUIDField()
    name = serializers.CharField()
    has_token = serializers.BooleanField()
    last_seen_at = serializers.DateTimeField(allow_null=True)
    program_version = serializers.CharField()
    # Kind of data: when its source was last read.
    data_until = serializers.DictField(child=serializers.DateTimeField())


class ClientsSerializer(serializers.Serializer[dict[str, Any]]):
    clients = ClientSerializer(many=True)


class TokenSerializer(serializers.Serializer[dict[str, str]]):
    # Shown only in this answer; the server keeps nothing but its digest.
    token = serializers.CharField()


class MomentField(serializers.DateTimeField):
    """A moment with its zone. Without one the server would guess, wrong by an hour or two."""

    def to_internal_value(self, data: Any) -> Any:
        try:
            moment = datetime.fromisoformat(data)
        except (TypeError, ValueError) as error:
            raise serializers.ValidationError from error
        if moment.tzinfo is None or moment.year < _FIRST_YEAR:
            raise serializers.ValidationError
        return moment


class BatchSerializer(StrictSerializer):
    # Only the label. The domain reads the records, so a refusal of one leaves a trace.
    id = serializers.UUIDField()
    kind = serializers.RegexField(rf"^{KIND.pattern}\Z", trim_whitespace=False)
    format_version = serializers.IntegerField(min_value=1, max_value=_LARGEST_VERSION)
    read_at = MomentField()
    records = serializers.ListField(child=serializers.DictField())


class ReceivedBatchSerializer(serializers.Serializer[dict[str, Any]]):
    # The program deletes its copy only when it sees the number of this very batch.
    id = serializers.UUIDField()
