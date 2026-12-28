from typing import Any

from rest_framework import serializers

from core.api.serializers import StrictSerializer


class NewFileSerializer(StrictSerializer):
    file = serializers.FileField()
    owner_kind = serializers.RegexField(r"^[a-z][a-z0-9_]{0,49}$")
    owner_id = serializers.UUIDField()


class AddedFileSerializer(serializers.Serializer[dict[str, Any]]):
    id = serializers.UUIDField()
