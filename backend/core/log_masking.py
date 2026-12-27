"""Phone numbers and e-mail addresses never reach the logs (docs/09 §2)."""

import re
from collections.abc import Mapping, MutableMapping
from typing import Any

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Nine digits, however grouped, with an optional country prefix. The lookarounds spare identifiers.
PHONE = re.compile(r"(?<![\w-])(?:(?:\+|00)48[ -]?)?\d(?:[ -]?\d){8}(?![\w-])")


def mask_personal_data(
    _logger: object, _method: str, event_dict: MutableMapping[str, Any]
) -> Mapping[str, Any]:
    """Structlog processor: masks every text in the event, nested ones too."""
    return {key: _mask(value) for key, value in event_dict.items()}


def _mask(value: object) -> object:
    match value:
        case str():
            return PHONE.sub("[telefon]", EMAIL.sub("[e-mail]", value))
        case Mapping():
            return {key: _mask(nested) for key, nested in value.items()}
        case list() | tuple() | set() | frozenset():
            return [_mask(nested) for nested in value]
        case _:
            return value
