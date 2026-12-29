import re
from dataclasses import dataclass
from typing import Self

_SEPARATORS = re.compile(r"[\s\-]")
_DIGITS = re.compile(r"[0-9]{8}|[0-9]{12,14}")
_LENGTH = 13


@dataclass(frozen=True, slots=True)
class Ean:
    """The number under the bar code, as GTIN-13.

    A wrong one is kept as it was typed and marked: the person sees the mistake, and nothing is
    lost. Not unique, because makers use one number for several colours.
    """

    value: str
    is_valid: bool

    @classmethod
    def read(cls, typed: str) -> Self:
        text = _SEPARATORS.sub("", typed)
        if not text:
            return cls("", is_valid=True)
        # Shorter numbers and the fourteen-digit one with a zero mean the same with zeros in front.
        number = text.lstrip("0").rjust(_LENGTH, "0")
        if not _DIGITS.fullmatch(text) or len(number) != _LENGTH or not _is_ean(number):
            return cls(typed.strip(), is_valid=False)
        return cls(number, is_valid=True)


def _is_ean(number: str) -> bool:
    digits = [int(sign) for sign in number]
    # Zeros pass every control sum, and programs write them where a number is missing.
    return any(digits) and (sum(digits[::2]) + 3 * sum(digits[1::2])) % 10 == 0
