from collections.abc import Iterable
from enum import StrEnum
from typing import Any

from rest_framework import serializers


def one_of(values: type[StrEnum], **options: Any) -> serializers.ChoiceField:
    """Reads the name of a value and gives the value itself."""
    return serializers.ChoiceField(choices=[(one, one.name) for one in values], **options)


def optional_text(longest: int) -> serializers.CharField:
    return serializers.CharField(required=False, allow_blank=True, max_length=longest)


class UniqueList(serializers.ListField):
    """A set written as a list; the order says nothing, so what comes in twice is a mistake."""

    def to_internal_value(self, data: Any) -> Any:
        values: Iterable[Any] = super().to_internal_value(data)
        unique = tuple(dict.fromkeys(values))
        if len(unique) != len(data):
            raise serializers.ValidationError(["Wartości się powtarzają."])
        return unique
