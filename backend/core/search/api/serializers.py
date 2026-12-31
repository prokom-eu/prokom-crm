from typing import Any

from rest_framework import serializers

from core.api.serializers import StrictSerializer
from core.search.application.queries import LONGEST


class SearchSerializer(StrictSerializer):
    text = serializers.CharField(max_length=LONGEST, allow_blank=True)


class HitSerializer(serializers.Serializer[Any]):
    # Not a closed list: the core does not know which apps there are.
    kind = serializers.CharField(source="record.kind")
    id = serializers.UUIDField(source="record.id")
    title = serializers.CharField()
    detail = serializers.CharField()


class HitsSerializer(serializers.Serializer[Any]):
    hits = HitSerializer(many=True)
