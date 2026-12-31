"""Numbers among other words: "Pan Jan, 600 000 000, NIP 123-456-32-18"."""

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field, replace

from apps.customers.domain.identity import InvalidNipError, InvalidPhoneError, Nip, Phone

# Digits with nothing between them but what people put inside one number.
_RUN = re.compile(r"\+?[0-9]+(?:[\s().\-/]{1,3}\+?[0-9]+)*")
_GROUP = re.compile(r"\+?[0-9]+")
# How people divide a number. why: joining whatever stands side by side would make a number that
# nobody has written out of "600 000 00" and "3 cameras".
_NIPS = {(10,), (3, 3, 2, 2), (3, 2, 2, 3)}
_PHONES = {(9,), (3, 3, 3), (2, 3, 2, 2), (3, 2, 2, 2), (2, 7), (3, 6)}
_MOST_GROUPS = 4
_POLAND = re.compile(r"(?:\+|00)48([0-9]*)|48([0-9]{9})|48()")
# Enough of a number abroad; the next group already belongs to something else.
_ENOUGH_ABROAD = 9
# A pasted sheet is not a note about a customer.
_MOST_NUMBERS = 20


@dataclass(frozen=True, slots=True)
class Numbers:
    nips: tuple[str, ...] = field(default=(), repr=False)
    phones: tuple[str, ...] = field(default=(), repr=False)


@dataclass(frozen=True, slots=True)
class _Found:
    groups: int
    nip: str = ""
    phone: str = ""


def numbers_in(*texts: str) -> Numbers:
    """A guess for a person to check: nine digits in a row may also be an amount."""
    found = [
        one
        for text in texts
        # why: a number never goes on in the next line.
        for line in text.splitlines()
        for run in _RUN.findall(line)
        for one in _in_run(_GROUP.findall(run))
    ]
    return Numbers(_first_of(one.nip for one in found), _first_of(one.phone for one in found))


def _in_run(groups: list[str]) -> Iterator[_Found]:
    at = 0
    while at < len(groups):
        found = (
            _nip_at(groups, at)
            or _phone_with_poland_at(groups, at)
            or _phone_at(groups, at)
            or _phone_abroad_at(groups, at)
        )
        if found:
            yield found
        at += found.groups if found else 1


def _nip_at(groups: list[str], at: int) -> _Found | None:
    for size, written in _divided_like(_NIPS, groups[at : at + _MOST_GROUPS]):
        try:
            return _Found(size, nip=Nip(written).value)
        except InvalidNipError:
            continue
    return None


def _phone_at(groups: list[str], at: int) -> _Found | None:
    for size, written in _divided_like(_PHONES, groups[at : at + _MOST_GROUPS]):
        if phone := _phone(written):
            return _Found(size, phone=phone)
    return None


def _phone_with_poland_at(groups: list[str], at: int) -> _Found | None:
    """The country may stand alone or together with the beginning of the number."""
    country = _POLAND.fullmatch(groups[at])
    if country is None:
        return None
    beginning = [rest for rest in country.groups() if rest]
    found = _phone_at([*beginning, *groups[at + 1 : at + 1 + _MOST_GROUPS]], 0)
    return replace(found, groups=found.groups + 1 - len(beginning)) if found else None


def _phone_abroad_at(groups: list[str], at: int) -> _Found | None:
    """Every country divides its numbers in another way, so it ends when it is long enough."""
    if not groups[at].startswith(("+", "00")):
        return None
    written, size = groups[at], 1
    for group in groups[at + 1 : at + 1 + _MOST_GROUPS]:
        is_other = group.startswith("+") or len(group) == 1
        if is_other or len(written) > _ENOUGH_ABROAD + len("+42"):
            break
        written, size = written + group, size + 1
    phone = _phone(written)
    return _Found(size, phone=phone) if phone else None


def _divided_like(layouts: set[tuple[int, ...]], groups: list[str]) -> Iterator[tuple[int, str]]:
    """From the longest, with the number of groups that were taken."""
    for size in range(len(groups), 0, -1):
        # why: a plus begins another number.
        if tuple(map(len, groups[:size])) in layouts and "+" not in (
            written := "".join(groups[:size])
        ):
            yield size, written


def _phone(written: str) -> str:
    try:
        return Phone(written).value
    except InvalidPhoneError:
        return ""


def _first_of(numbers: Iterable[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(one for one in numbers if one))[:_MOST_NUMBERS]
