from typing import Any

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from core.api.serializers import StrictSerializer


@extend_schema_field(OpenApiTypes.BINARY)
class _Content(serializers.FileField):
    """why: the generator describes a file as an address, which is what the answers of DRF hold."""


class NewFileSerializer(StrictSerializer):
    file = _Content()
    owner_kind = serializers.RegexField(r"^[a-z][a-z0-9_]{0,49}$")
    owner_id = serializers.UUIDField()


class AddedFileSerializer(serializers.Serializer[dict[str, Any]]):
    id = serializers.UUIDField()
