"""Numbers among other words: "Pan Jan, 600 000 000, NIP 123-456-32-18"."""

import re
from dataclasses import dataclass, field

from apps.customers.domain.identity import InvalidNipError, InvalidPhoneError, Nip, Phone

# Digits with nothing between them but what people put inside one number.
_RUN = re.compile(r"\+?\d+(?:[\s().\-/]{1,3}\+?\d+)*", re.ASCII)
_GROUP = re.compile(r"\+?\d+", re.ASCII)
# "18 00 00 000" or "+48 60 00 00 000": nobody writes one number in more parts.
_MOST_GROUPS = 6


@dataclass(frozen=True, slots=True)
class Numbers:
    nips: tuple[str, ...] = field(default=(), repr=False)
    phones: tuple[str, ...] = field(default=(), repr=False)


def numbers_in(text: str) -> Numbers:
    """A guess for a person to check: nine digits in a row may also be an amount."""
    nips: dict[str, None] = {}
    phones: dict[str, None] = {}
    for run in _RUN.findall(text):
        groups = _GROUP.findall(run)
        while groups:
            taken = 1
            # why: from the longest, or "+48 600 000 000" would lose its country.
            for size in range(min(len(groups), _MOST_GROUPS), 0, -1):
                written = "".join(groups[:size])
                if nip := _nip(written):
                    nips[nip] = None
                elif phone := _phone(written):
                    phones[phone] = None
                else:
                    continue
                taken = size
                break
            groups = groups[taken:]
    return Numbers(tuple(nips), tuple(phones))


def _nip(written: str) -> str:
    try:
        return Nip(written).value
    except InvalidNipError:
        return ""


def _phone(written: str) -> str:
    try:
        return Phone(written).value
    except InvalidPhoneError:
        return ""
