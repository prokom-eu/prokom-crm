from collections.abc import Mapping
from typing import Any

from rest_framework import serializers
from rest_framework.exceptions import ValidationError


class StrictSerializer(serializers.Serializer[Any]):
    """For everything that comes in: a field nobody expects is an error (docs/21 §3)."""

    def to_internal_value(self, data: Any) -> Any:
        if isinstance(data, Mapping):
            unknown = {str(name) for name in data} - set(self.fields)
            if unknown:
                raise ValidationError({_sendable(name): ["Nieznane pole."] for name in unknown})
        return super().to_internal_value(data)


def _sendable(name: str) -> str:
    """The name comes from outside, and half of a sign would break the answer."""
    return name.encode("utf-8", "replace").decode()


class MissingSerializer(serializers.Serializer[dict[str, Any]]):
    rule = serializers.CharField()
    message = serializers.CharField()


class ProblemSerializer(serializers.Serializer[dict[str, Any]]):
    """Problem Details, the only format of errors (docs/03 §6)."""

    type = serializers.CharField()
    title = serializers.CharField()
    status = serializers.IntegerField()
    code = serializers.CharField()
    errors = serializers.DictField(  # type: ignore[assignment]  # why: the field shadows `Serializer.errors`, unused here
        child=serializers.ListField(child=serializers.CharField()), required=False
    )
    reasons = serializers.ListField(child=serializers.CharField(), required=False)
    retry_after = serializers.IntegerField(required=False)
    # What is missing to go further, and who was first.
    missing = serializers.ListField(child=MissingSerializer(), required=False)
    owner = serializers.CharField(required=False)
    # A link that opens nothing any more: how long it did, and whom to ask.
    valid_until = serializers.DateField(required=False)
    phone = serializers.CharField(required=False)
    email = serializers.CharField(required=False)
    has_newer = serializers.BooleanField(required=False)


class AddedSerializer(serializers.Serializer[dict[str, Any]]):
    """The answer to everything that adds one record."""

    id = serializers.UUIDField()


class HealthSerializer(serializers.Serializer[dict[str, str]]):
    status = serializers.CharField()
