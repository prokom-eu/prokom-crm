from typing import Any

from rest_framework import serializers

from apps.bridge.application.commands import LONGEST_NAME
from apps.bridge.domain.batches import KIND, LONGEST_SOURCE_ID
from core.api.serializers import StrictSerializer

_LARGEST_VERSION = 1000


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


class RecordSerializer(StrictSerializer):
    # why: "invalid" values are for the domain, which first looks at the version of the format.
    source_id = serializers.CharField(max_length=LONGEST_SOURCE_ID, allow_blank=True)
    content = serializers.DictField()


class BatchSerializer(StrictSerializer):
    id = serializers.UUIDField()
    kind = serializers.RegexField(rf"^{KIND.pattern}\Z")
    format_version = serializers.IntegerField(min_value=1, max_value=_LARGEST_VERSION)
    read_at = serializers.DateTimeField()
    records = RecordSerializer(many=True)


class ReceivedBatchSerializer(serializers.Serializer[dict[str, Any]]):
    # The program deletes its copy only when it sees the number of this very batch.
    id = serializers.UUIDField()
