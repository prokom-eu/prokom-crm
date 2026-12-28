"""The only way for a record to become text for an AI model (docs/10 §3)."""

from collections.abc import Set

from django.db.models import Model

from core.dataclass.classes import DataClass
from core.dataclass.fields import class_of


class NeverForAiError(ValueError):
    """Somebody tried to allow a class that no agent may ever get."""


def fields_for_ai(record: Model, *, allowed: Set[DataClass]) -> dict[str, object]:
    """Fields of the allowed classes. The rest, also a field without a class, is left out.

    A record that has a class of its own (`data_class`) goes out only when that class is allowed.
    """
    if DataClass.NEVER_FOR_AI in allowed:
        raise NeverForAiError
    if getattr(record, "data_class", None) not in {None, *allowed}:
        return {}
    return {
        field.name: field.value_from_object(record)
        for field in record._meta.concrete_fields
        if class_of(field) in allowed
    }
