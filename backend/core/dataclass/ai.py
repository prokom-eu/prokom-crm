"""The only way for a record to become text for an AI model (docs/10 §3)."""

from collections.abc import Set

from django.db.models import Model

from core.dataclass.classes import DataClass
from core.dataclass.fields import class_of

_MAY_BE_ALLOWED = frozenset(DataClass) - {DataClass.NEVER_FOR_AI}


class NeverForAiError(ValueError):
    """Somebody tried to allow a class that no agent may ever get, or that does not exist."""


def fields_for_ai(record: Model, *, allowed: Set[DataClass]) -> dict[str, object]:
    """Fields of the allowed classes. The rest, also a field without a class, is left out.

    A record that has a class of its own (`data_class`) goes out only when that class is allowed.
    """
    if not allowed <= _MAY_BE_ALLOWED:
        raise NeverForAiError
    # why: an empty class of a record is a missing decision, so it means a refusal.
    if hasattr(record, "data_class") and record.data_class not in allowed:
        return {}
    return {
        field.name: field.value_from_object(record)
        for field in record._meta.concrete_fields
        if class_of(field) in allowed
    }
