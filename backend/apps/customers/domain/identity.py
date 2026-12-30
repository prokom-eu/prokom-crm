"""What we recognise a customer by. Errors carry no value: their text reaches the logs."""

import re
import unicodedata
from dataclasses import dataclass

from core.domain.errors import DomainError

_NIP_WEIGHTS = (6, 5, 7, 2, 3, 4, 5, 6, 7)
_REGON_WEIGHTS = {9: (8, 9, 2, 3, 4, 5, 6, 7), 14: (2, 4, 8, 5, 0, 9, 7, 3, 6, 1, 2, 4, 8)}
_SEPARATORS = re.compile(r"[\s().\-/]")
_POLISH_PHONE = re.compile(r"[1-9][0-9]{8}")
_PHONE = re.compile(r"\+[1-9][0-9]{7,14}")
_EMAIL = re.compile(r"[^\s@<>\",;]+@[^\s@<>\",;.]+(\.[^\s@<>\",;.]+)+")
_LONGEST_KEY = 300
_LONGEST_EMAIL = 254
# Says what kind of company it is, not which one. Compared after `_plain`, the longest first.
_LEGAL_FORMS = re.compile(
    r"\b(spolka z ograniczona odpowiedzialnoscia|spolka z o ?o|sp z ?o ?o|spolka komandytowa"
    r"|spolka jawna|spolka cywilna|spolka akcyjna|sp k|sp j|s c|s a|p ?p ?h ?u|p ?h ?u)\b"
)


class InvalidNipError(DomainError, code="invalid_nip"):
    pass


class InvalidRegonError(DomainError, code="invalid_regon"):
    pass


class InvalidPhoneError(DomainError, code="invalid_phone"):
    pass


class InvalidEmailError(DomainError, code="invalid_email"):
    pass


@dataclass(frozen=True, slots=True)
class Nip:
    """Number of a taxpayer: ten digits. Not unique: schools buy on the NIP of the commune."""

    value: str

    def __post_init__(self) -> None:
        digits = _SEPARATORS.sub("", self.value).upper().removeprefix("PL")
        if not _is_number(digits, 10) or _control(digits, _NIP_WEIGHTS) != int(digits[-1]):
            raise InvalidNipError
        object.__setattr__(self, "value", digits)


@dataclass(frozen=True, slots=True)
class Regon:
    """Nine digits for a company, fourteen for its local unit."""

    value: str

    def __post_init__(self) -> None:
        digits = _SEPARATORS.sub("", self.value)
        weights = _REGON_WEIGHTS.get(len(digits))
        if weights is None or not _is_number(digits, len(digits)):
            raise InvalidRegonError
        if _control(digits, weights) % 10 != int(digits[-1]):
            raise InvalidRegonError
        object.__setattr__(self, "value", digits)


@dataclass(frozen=True, slots=True)
class Phone:
    """With the country (E.164). Nine digits alone mean a number in Poland."""

    value: str

    def __post_init__(self) -> None:
        text = _SEPARATORS.sub("", self.value)
        if text.startswith("00"):
            text = "+" + text[2:]
        if _POLISH_PHONE.fullmatch(text):
            text = "+48" + text
        elif text.startswith("48"):
            text = "+" + text
        is_whole = not text.startswith("+48") or _POLISH_PHONE.fullmatch(text[3:])
        if not _PHONE.fullmatch(text) or not is_whole:
            raise InvalidPhoneError
        object.__setattr__(self, "value", text)


@dataclass(frozen=True, slots=True)
class Email:
    value: str

    def __post_init__(self) -> None:
        text = self.value.strip().lower()
        is_text = text.isprintable() and len(text) <= _LONGEST_EMAIL
        if not is_text or not _EMAIL.fullmatch(text):
            raise InvalidEmailError
        object.__setattr__(self, "value", text)


def name_key(name: str) -> str:
    """The same for two ways of writing one name; empty for a name that says nothing."""
    plain = _plain(name)
    # why: taking a letter apart may make a long name longer than the column.
    return " ".join(_LEGAL_FORMS.sub(" ", plain).split())[:_LONGEST_KEY]


def _plain(text: str) -> str:
    # why: "ł" is a letter of its own, so taking the accents away leaves it as it was.
    letters = unicodedata.normalize("NFKD", text.lower().replace("ł", "l"))
    without_accents = "".join(sign for sign in letters if not unicodedata.combining(sign))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", without_accents).split())


def _is_number(digits: str, length: int) -> bool:
    # why: `isdigit` alone accepts digits of other alphabets. Zeros pass every control sum.
    return len(digits) == length and digits.isascii() and digits.isdigit() and set(digits) != {"0"}


def _control(digits: str, weights: tuple[int, ...]) -> int:
    return sum(int(digit) * weight for digit, weight in zip(digits, weights, strict=False)) % 11
