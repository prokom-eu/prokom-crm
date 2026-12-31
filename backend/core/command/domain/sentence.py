"""What a sentence from the bar asks for (docs/22 §3). A proposal only: nothing happens here."""

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time
from decimal import Decimal
from enum import StrEnum
from itertools import product
from uuid import UUID

from core.command.domain.when import fold, moment, read_when
from core.command.domain.words import shared, words_of
from core.domain.money import InvalidAmountError, Money, vat_rate_on

# More of them means that the words are too general, so nobody is chosen.
MOST_ALIKE = 3
_AMOUNT = re.compile(r"(\d[\d ]*(?:[.,]\d{1,2})?)\s*(?:zl\s*)?(netto|brutto)")
_LINKS = r"(?:o|do|dla|u|w|we|z|ze|na|zeby|aby)"
_FIRST_LINK = re.compile(rf"^\s*(?:{_LINKS}\s+)+")
_LAST_LINK = re.compile(rf"(?:(?:^|\s+){_LINKS})+\s*$")
_FOR = re.compile(r"\bdla\s+(\S+)(?:\s+(\S+))?")


class Kind(StrEnum):
    """Those that the core knows by itself. The rest comes from the apps."""

    AMOUNT = "amount"
    SEARCH = "search"
    DRAFT = "draft"
    UNKNOWN = "unknown"


class Need(StrEnum):
    """What a person still has to give."""

    TEXT = "text"
    TIME = "at"


class Warned(StrEnum):
    HOLIDAY = "holiday"
    WEEKEND = "weekend"
    PAST = "past"


class Usual(StrEnum):
    """The hour of a day named without one."""

    OPENING = "opening"
    CLOSING = "closing"


@dataclass(frozen=True, slots=True, kw_only=True)
class Verb:
    """One command of an app. `starts` are written as `fold` gives them, the shortest too."""

    kind: str
    starts: tuple[str, ...]
    # Without a customer it is not this command.
    about_customer: bool = False
    for_somebody: bool = False
    needs: tuple[Need, ...] = ()
    usual: Usual = Usual.OPENING


@dataclass(frozen=True, slots=True)
class Named:
    """A customer or a colleague, with every name that points at them."""

    id: UUID
    name: str
    also: tuple[str, ...] = ()
    phone: str = ""
    line: str = ""


@dataclass(frozen=True, slots=True)
class Amount:
    net: Money
    vat: Money
    gross: Money


@dataclass(frozen=True, slots=True, kw_only=True)
class Proposal:
    kind: str
    text: str = ""
    customer: Named | None = None
    # Nobody means the person who is asking.
    assignee: Named | None = None
    at: datetime | None = None
    warning: Warned | None = None
    needs: tuple[Need, ...] = ()
    amount: Amount | None = None
    number: str = ""


@dataclass(frozen=True, slots=True, kw_only=True)
class World:
    """What the person who asks may use and see."""

    # On the clock of the company.
    now: datetime
    opens: time
    closes: time
    warning_on: Callable[[date], Warned | None]
    verbs: Sequence[Verb]
    # A number alone: its kind and how it is written down.
    number_of: Callable[[str], tuple[str, str] | None]
    # Customers with at least one of these words, perhaps in another form.
    customers: Callable[[tuple[str, ...]], Sequence[Named]]
    colleagues: Callable[[Verb], Sequence[Named]]


def understand(text: str, world: World) -> list[Proposal]:
    """The best first. There is more than one when a name fits more than one customer."""
    text = " ".join(text.split())
    if not any(sign.isalpha() for sign in text):
        number = world.number_of(text)
        known = Proposal(kind=number[0], number=number[1]) if number else None
        return [known or Proposal(kind=Kind.UNKNOWN)]
    if amount := _amount(text, world.now.date()):
        return [Proposal(kind=Kind.AMOUNT, amount=amount)]
    for verb, rest in _asked_for(text, world.verbs):
        if proposals := _command(verb, rest, world):
            return proposals
    return [_case(text, world)]


def _asked_for(text: str, verbs: Sequence[Verb]) -> list[tuple[Verb, str]]:
    folded = fold(text)
    starts = [(start, verb) for verb in verbs for start in verb.starts]
    return [
        (verb, text[len(start) :])
        for start, verb in sorted(starts, key=lambda one: -len(one[0]))
        if folded == start or folded.startswith(f"{start} ")
    ]


def _command(verb: Verb, text: str, world: World) -> list[Proposal]:
    when, rest = read_when(text, world.now)
    people: Sequence[Named | None] = (None,)
    if verb.for_somebody:
        people, rest = _somebody(rest, world.colleagues(verb))
    title = _title(rest)
    customers: Sequence[Named | None] = _customers(title, world)
    if not customers:
        if verb.about_customer:
            return []
        customers = (None,)
    usual = world.opens if verb.usual is Usual.OPENING else world.closes
    at = moment(when, world.now, usual)
    return [
        Proposal(
            kind=verb.kind,
            text=(what := "" if customer and _is_all(title, customer) else title),
            customer=customer,
            assignee=person,
            at=at,
            warning=_warning(at, world),
            needs=tuple(_missing(verb, what, customer, at)),
            number=customer.phone if customer else "",
        )
        for customer, person in list(product(customers, people))[:MOST_ALIKE]
    ]


def _missing(verb: Verb, title: str, customer: Named | None, at: datetime | None) -> list[Need]:
    lacks = {Need.TEXT: not title and customer is None, Need.TIME: at is None}
    return [need for need in verb.needs if lacks[need]]


def _warning(at: datetime | None, world: World) -> Warned | None:
    if at is None:
        return None
    return Warned.PAST if at <= world.now else world.warning_on(at.date())


def _case(text: str, world: World) -> Proposal:
    """Without a verb it is something to write down. One word that we know is a question."""
    customers = _customers(text, world)
    customer = customers[0] if len(customers) == 1 else None
    is_question = bool(customers) and " " not in text
    return Proposal(kind=Kind.SEARCH if is_question else Kind.DRAFT, text=text, customer=customer)


def _customers(text: str, world: World) -> list[Named]:
    words = words_of(text)
    return _best(words, world.customers(words)) if words else []


def _best(words: tuple[str, ...], known: Sequence[Named]) -> list[Named]:
    """Those with the most words in common, unless there are too many of them."""
    points = [(len(_words_for(words, one)), one) for one in known]
    most = max((count for count, _ in points), default=0)
    best = [one for count, one in points if count == most] if most else []
    return best if len(best) <= MOST_ALIKE else []


def _words_for(words: tuple[str, ...], somebody: Named) -> tuple[str, ...]:
    return max((shared(words, name) for name in (somebody.name, *somebody.also)), key=len)


def _is_all(title: str, customer: Named) -> bool:
    return len(_words_for(words_of(title), customer)) == len(title.split())


def _somebody(text: str, colleagues: Sequence[Named]) -> tuple[Sequence[Named | None], str]:
    """ "Dla Pawła" may be a colleague; if it is not, it stays in the text."""
    for found in _FOR.finditer(fold(text)):
        # First with the surname, then without it.
        for last in (2, 1):
            words = words_of(text[found.start(1) : found.end(last)]) if found[last] else ()
            best = _best(words, colleagues) if words else []
            if best and len(_words_for(words, best[0])) == len(words):
                return best, f"{text[: found.start()]} {text[found.end(last) :]}"
    return (None,), text


def _title(text: str) -> str:
    text = " ".join(text.split()).strip(" ,;")
    if first := _FIRST_LINK.match(fold(f"{text} ")):
        text = text[first.end() :]
    if last := _LAST_LINK.search(fold(text)):
        text = text[: last.start()]
    return text.strip(" ,;")


def _amount(text: str, day: date) -> Amount | None:
    found = _AMOUNT.fullmatch(fold(text))
    if not found:
        return None
    rate = vat_rate_on("23", day).percent
    try:
        given = Money(Decimal(found[1].replace(" ", "").replace(",", ".")))
        if found[2] == "netto":
            vat = given * rate / 100
            return Amount(given, vat, given + vat)
        net = given * 100 / (rate + 100)
        return Amount(net, given - net, given)
    except InvalidAmountError:
        return None
