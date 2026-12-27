"""Results of actions as JSON and back, so a repeated call gives back the same object.

The set of types is closed on purpose: no `float`, and nothing that would need `pickle`.
"""

import types
from collections.abc import Callable
from dataclasses import fields, is_dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Union, get_args, get_origin, get_type_hints
from uuid import UUID

type Json = bool | int | str | list[Json] | dict[str, Json] | None

_PLAIN = (bool, int, str)
_FROM_TEXT: dict[type, Callable[[str], object]] = {
    Decimal: Decimal,
    UUID: UUID,
    datetime: datetime.fromisoformat,
    date: date.fromisoformat,
}
_ITEM_AND_ELLIPSIS = 2


class UnstorableTypeError(TypeError):
    """An action takes or returns something that cannot be stored without loss."""


def dump(value: object) -> Json:
    if isinstance(value, Enum):
        return dump(value.value)
    if value is None or isinstance(value, _PLAIN):
        return value
    if isinstance(value, datetime | date):
        return value.isoformat()
    if isinstance(value, Decimal | UUID):
        return str(value)
    if isinstance(value, list | tuple):
        return [dump(item) for item in value]
    if is_dataclass(value) and not isinstance(value, type):
        return {field.name: dump(getattr(value, field.name)) for field in fields(value)}
    raise UnstorableTypeError(type(value))


def loader(kind: Any) -> Callable[[Any], Any]:
    """How to read `kind` back. An unsupported type fails here, before anybody uses the action."""
    if kind is None or kind is type(None) or kind in _PLAIN:
        return lambda raw: raw
    if kind in _FROM_TEXT:
        return _FROM_TEXT[kind]
    if get_origin(kind) in {Union, types.UnionType}:
        return _optional(kind)
    if get_origin(kind) in {list, tuple}:
        return _sequence(kind)
    if isinstance(kind, type) and issubclass(kind, Enum):
        return kind
    if isinstance(kind, type) and is_dataclass(kind):
        return _record(kind)
    raise UnstorableTypeError(kind)


def _optional(kind: Any) -> Callable[[Any], Any]:
    options = [option for option in get_args(kind) if option is not type(None)]
    if len(options) != 1:
        # why: JSON does not say which of two types the value had.
        raise UnstorableTypeError(kind)
    load = loader(options[0])
    return lambda raw: None if raw is None else load(raw)


def _sequence(kind: Any) -> Callable[[Any], Any]:
    container, arguments = get_origin(kind), get_args(kind)
    if container is tuple and (len(arguments) != _ITEM_AND_ELLIPSIS or arguments[1] is not ...):
        raise UnstorableTypeError(kind)
    load = loader(arguments[0])
    return lambda raw: container(load(item) for item in raw)


def _record(kind: Any) -> Callable[[Any], Any]:
    hints = get_type_hints(kind)
    loaders = {field.name: loader(hints[field.name]) for field in fields(kind)}
    return lambda raw: kind(**{name: load(raw[name]) for name, load in loaders.items()})
