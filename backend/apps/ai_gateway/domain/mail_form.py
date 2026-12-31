"""What a model may say about a mail. Its answer is as foreign as the mail itself (docs/10 §4)."""

import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date

from core.domain.errors import DomainError
from core.domain.lines import BusinessLine
from core.log_masking import EMAIL

KINDS = ("SALE", "REQUEST", "TENDER", "COMPLAINT")
FIELDS: Mapping[str, str] = {
    "kind": f"one of {', '.join(KINDS)}",
    "line": f"one of {', '.join(BusinessLine)}",
    "customer_name": "name of the company or of the person who writes, or empty",
    "nip": "Polish tax number of the customer, ten digits, or empty",
    "need": "what the customer needs, in one Polish sentence, without addresses",
    "due": "date by which the customer needs it, YYYY-MM-DD, or empty",
}
_LONGEST_NEED, _LONGEST_NAME = 1000, 200
_NIP = re.compile(r"\d{10}", re.ASCII)
# A scheme, `www.`, or a bare domain with a path.
_LINK = re.compile(r"(?:\w+://|www\.)\S+|\b(?:[\w-]+\.)+[a-z]{2,}/\S*", re.IGNORECASE)
_SPACED_OUT = re.compile(r"\s*(?:@|[(\[{]\s*(?:at|małpa)\s*[)\]}])\s*", re.IGNORECASE)
_NO_ADDRESS = "[adres]"


class InvalidFormError(DomainError, code="ai_form_invalid"):
    """Carries nothing: the wrong value may quote the mail."""


@dataclass(frozen=True, slots=True, kw_only=True)
class MailForm:
    kind: str
    line: BusinessLine
    customer_name: str = field(repr=False)
    nip: str = field(repr=False)
    need: str = field(repr=False)
    due: date | None


def read_mail_form(content: Mapping[str, object]) -> MailForm:
    said = {name: value for name, value in content.items() if isinstance(value, str)}
    if content.keys() != FIELDS.keys() or len(said) != len(FIELDS) or said["kind"] not in KINDS:
        raise InvalidFormError
    try:
        return MailForm(
            kind=said["kind"],
            line=BusinessLine(said["line"]),
            customer_name=_text(said["customer_name"], longest=_LONGEST_NAME),
            nip=_nip(said["nip"]),
            need=_text(said["need"], longest=_LONGEST_NEED, is_needed=True),
            due=date.fromisoformat(said["due"]) if said["due"] else None,
        )
    except ValueError:
        # why: the text of a ValueError repeats the wrong value.
        raise InvalidFormError from None


def _text(said: str, *, longest: int, is_needed: bool = False) -> str:
    """One line without e-mails and links, so a hidden order does not lead a person anywhere.

    An aid and not a wall: an address can be written in many ways. The wall is that a proposal has
    no field for a recipient.
    """
    usual = _SPACED_OUT.sub("@", _visible(unicodedata.normalize("NFKC", said)))
    text = " ".join(_LINK.sub(_NO_ADDRESS, EMAIL.sub(_NO_ADDRESS, usual)).split())
    if len(text) > longest or (is_needed and not text):
        raise InvalidFormError
    return text


def _visible(text: str) -> str:
    """Without signs that nobody sees: a zero byte breaks the database, others turn text around."""
    return "".join(
        sign for sign in text if sign.isspace() or not unicodedata.category(sign).startswith("C")
    )


def _nip(said: str) -> str:
    """A wrong number is as good as none: the customer may have mistyped it in the mail."""
    digits = re.sub(r"[\s-]", "", said).upper().removeprefix("PL")
    return digits if _NIP.fullmatch(digits) else ""
