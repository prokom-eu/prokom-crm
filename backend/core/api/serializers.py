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
                raise ValidationError({name: ["Nieznane pole."] for name in sorted(unknown)})
        return super().to_internal_value(data)


class ProblemSerializer(serializers.Serializer[dict[str, Any]]):
    """Problem Details, the only format of errors (docs/03 §7)."""

    type = serializers.CharField()
    title = serializers.CharField()
    status = serializers.IntegerField()
    code = serializers.CharField()
    errors = serializers.DictField(  # type: ignore[assignment]  # why: the field shadows `Serializer.errors`, unused here
        child=serializers.ListField(child=serializers.CharField()), required=False
    )
    reasons = serializers.ListField(child=serializers.CharField(), required=False)
    retry_after = serializers.IntegerField(required=False)


class HealthSerializer(serializers.Serializer[dict[str, str]]):
    status = serializers.CharField()
