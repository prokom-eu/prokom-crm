"""Phone numbers, e-mail addresses and rows of the database never reach the logs (docs/09 §2)."""

import re
from collections.abc import Mapping, MutableMapping
from typing import Any

# `%40`, `%2540`, `%2B` and `%20` are "@", "@" encoded twice, "+" and a space in URLs.
# The bounded name keeps the search linear on long texts.
EMAIL = re.compile(r"[\w.+%-]{1,64}(?:@|%(?:25)*40)[\w-]+(?:\.[\w-]+)+", re.IGNORECASE)

_GAP = r"(?:[\s.()+\-\u2010-\u2013]|%20){0,3}"
_PLUS = r"(?:\+|%2B)"
_OCTET = r"(?:25[0-5]|2[0-4]\d|1?\d?\d)"
# The boundaries spare longer identifiers, UUIDs, IP addresses and decimal fractions.
# "/" separates only full groups of three, because offer numbers use it too (2027/01/014).
PHONE = re.compile(
    rf"""
    (?: (?<![^\W_]) | (?<=tel) | (?<=%[0-9A-F]{{2}}) )
    (?<!\d\.)
    (?! {_OCTET}(?:\.{_OCTET}){{3}} (?![\d.]) )
    (?:
        {_PLUS}\d(?:{_GAP}\d){{7,13}}
      | (?:(?:00)?48{_GAP} | 0{_GAP})?\d(?:{_GAP}\d){{8}}
      | \d{{3}}/\d{{3}}/\d{{3}}
    )
    (?![^\W_])(?!\.\d)
    """,
    re.VERBOSE | re.IGNORECASE,
)

# Postgres adds the whole refused row, or a piece of the query with its values, to the message.
# why: to the end of the text, because a value may have many lines and look like anything. Only the
# whole sentence of Python ends it: it is longer than a value that Postgres shows in a row.
DATABASE_VALUES = re.compile(
    r"""
    (?P<start> (?:^|\n|\\n)[ |]*(?:DETAIL|CONTEXT|QUERY|LINE\ \d+): | Failing\ row\ contains )
    .*?
    (?=
        \n[ |]*\n[ |]*
        (?: The\ above\ exception\ was\ the\ direct\ cause\ of\ the\ following\ exception:
          | During\ handling\ of\ the\ above\ exception,\ another\ exception\ occurred:
        )
      | \Z
    )
    """,
    re.VERBOSE | re.DOTALL,
)
# `invalid input syntax for type numeric: "12,50 zł"`. Other quotes hold names of constraints.
WRONG_VALUE = re.compile(
    r"(?P<start>invalid input (?:syntax|value) for [\w ]{1,60}: |value )"
    r"\".*?\"(?=\n|\\n|\Z| is out of)",
    re.DOTALL,
)


def mask_personal_data(
    _logger: object, _method: str, event_dict: MutableMapping[str, Any]
) -> Mapping[str, Any]:
    """Structlog processor: masks the whole event, nested values and keys too."""
    return {_mask_text(key): _mask(value) for key, value in event_dict.items()}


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
    without_values = WRONG_VALUE.sub(
        r"\g<start>[dane z bazy]", DATABASE_VALUES.sub(r"\g<start> [dane z bazy]", text)
    )
    return PHONE.sub("[telefon]", EMAIL.sub("[e-mail]", without_values))
