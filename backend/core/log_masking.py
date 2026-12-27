"""Phone numbers and e-mail addresses never reach the logs (docs/09 §2)."""

import re
from collections.abc import Mapping, MutableMapping
from typing import Any

# `%40` and `%2B` are "@" and "+" in URLs. The bounded name keeps the search linear on long texts.
EMAIL = re.compile(r"[\w.+%-]{1,64}(?:@|%40)[\w-]+(?:\.[\w-]+)+", re.IGNORECASE)

_GAP = r"[\s.()\-\u2010-\u2013]{0,3}"
_PLUS = r"(?:\+|%2B)"
# The boundaries spare longer identifiers, UUIDs, IP addresses and decimal fractions.
# "/" separates only full groups of three, because offer numbers use it too (2027/01/014).
PHONE = re.compile(
    rf"""
    (?<![^\W_])(?<!-)(?<!\d\.)
    (?:
        {_PLUS}\d(?:{_GAP}\d){{7,13}}
      | (?:(?:00)?48{_GAP})?\d(?:{_GAP}\d){{8}}
      | \d{{3}}/\d{{3}}/\d{{3}}
    )
    (?![^\W_])(?!-)(?!\.\d)
    """,
    re.VERBOSE | re.IGNORECASE,
)


def mask_personal_data(
    _logger: object, _method: str, event_dict: MutableMapping[str, Any]
) -> Mapping[str, Any]:
    """Structlog processor: masks the whole event, nested values and keys too."""
    return {key: _mask(value) for key, value in event_dict.items()}


def _mask(value: object) -> object:
    match value:
        case None | bool() | float():
            return value
        case int():
            return value if _mask_text(str(value)) == str(value) else "[telefon]"
        case str():
            return _mask_text(value)
        case Mapping():
            return {_mask_text(str(key)): _mask(nested) for key, nested in value.items()}
        case list() | tuple() | set() | frozenset():
            return [_mask(nested) for nested in value]
        case _:
            # why: the renderer would call repr() itself, after masking.
            return _mask_text(repr(value))


def _mask_text(text: str) -> str:
    return PHONE.sub("[telefon]", EMAIL.sub("[e-mail]", text))
