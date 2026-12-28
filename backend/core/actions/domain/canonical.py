"""One text for the same input of an action, so a key used with other data is noticed.

The set of types is closed on purpose: `float` or a random object has no single text.
"""

import json
from collections.abc import Mapping
from dataclasses import fields, is_dataclass
from datetime import date
from decimal import Decimal
from enum import Enum
from uuid import UUID

type _Json = bool | int | str | list[_Json] | dict[str, _Json] | None


class UnsupportedInputError(TypeError):
    """An action with a key takes something that cannot be compared with the next call."""


def canonical(inputs: Mapping[str, object]) -> str:
    return json.dumps({name: _plain(value) for name, value in inputs.items()}, sort_keys=True)


def _plain(value: object) -> _Json:
    if isinstance(value, Enum):
        return [type(value).__name__, value.name]
    if value is None or isinstance(value, bool | int | str):
        return value
    if isinstance(value, date | Decimal | UUID):
        return [type(value).__name__, str(value)]
    if isinstance(value, list | tuple):
        # why: with the name, or a list from an API could pretend to be one of the types below.
        return ["list", [_plain(item) for item in value]]
    if isinstance(value, dict) and all(isinstance(name, str) for name in value):
        return {name: _plain(item) for name, item in value.items()}
    if is_dataclass(value) and not isinstance(value, type):
        # why: with the name, because 10 percent is not 10 zlotys.
        content = {field.name: _plain(getattr(value, field.name)) for field in fields(value)}
        return [type(value).__name__, content]
    raise UnsupportedInputError(type(value))
