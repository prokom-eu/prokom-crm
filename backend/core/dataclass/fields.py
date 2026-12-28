"""Every field of a model says how secret it is: `email = confidential(models.EmailField())`."""

from typing import Any

from django.db.models import Field

from core.dataclass.classes import DataClass

_MARK = "_prokom_data_class"


class AlreadyClassifiedError(ValueError):
    """Two classes at one field: the outer one would silently win."""


def public[F: Field[Any, Any]](field: F) -> F:
    """May be shown to a customer, e.g. the name of a product."""
    return _mark(field, DataClass.PUBLIC)


def internal[F: Field[Any, Any]](field: F) -> F:
    """For the team, e.g. the stage of a case."""
    return _mark(field, DataClass.INTERNAL)


def confidential[F: Field[Any, Any]](field: F) -> F:
    """For a person with the right to it, e.g. a purchase price. Never for a customer."""
    return _mark(field, DataClass.CONFIDENTIAL)


def never_for_ai[F: Field[Any, Any]](field: F) -> F:
    """Passwords, wages, private mail: no AI model ever gets it."""
    return _mark(field, DataClass.NEVER_FOR_AI)


def class_of(field: Field[Any, Any]) -> DataClass | None:
    """None when the author of the model has forgotten; such a field goes nowhere."""
    return getattr(field, _MARK, None)


def _mark[F: Field[Any, Any]](field: F, data_class: DataClass) -> F:
    if class_of(field) is not None:
        raise AlreadyClassifiedError(class_of(field), data_class)
    setattr(field, _MARK, data_class)
    return field
