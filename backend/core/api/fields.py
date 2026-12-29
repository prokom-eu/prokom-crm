"""Fields shared by the serializers of every app."""

from collections.abc import Iterable
from enum import StrEnum
from typing import Any

from rest_framework import serializers


def one_of(values: type[StrEnum], **options: Any) -> serializers.ChoiceField:
    """Reads the name of a value and gives the value itself."""
    return serializers.ChoiceField(choices=[(one, one.name) for one in values], **options)


def optional_text(longest: int) -> serializers.CharField:
    return serializers.CharField(required=False, allow_blank=True, max_length=longest)


class ExactField(serializers.DecimalField):
    """An amount or a quantity, always as a text: a JSON number may already have lost its grosz."""

    def to_internal_value(self, data: Any) -> Any:
        if not isinstance(data, str):
            raise serializers.ValidationError(['Podaj liczbę jako tekst, np. "12.50".'])
        return super().to_internal_value(data)


def amount(**options: Any) -> ExactField:
    return ExactField(max_digits=12, decimal_places=2, **options)


def quantity() -> ExactField:
    return ExactField(max_digits=9, decimal_places=3, normalize_output=True)


class UniqueList(serializers.ListField):
    """A set written as a list; the order says nothing, so what comes in twice is a mistake."""

    def to_internal_value(self, data: Any) -> Any:
        values: Iterable[Any] = super().to_internal_value(data)
        unique = tuple(dict.fromkeys(values))
        if len(unique) != len(data):
            raise serializers.ValidationError(["Wartości się powtarzają."])
        return unique
