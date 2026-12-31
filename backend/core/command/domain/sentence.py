"""What a sentence from the bar asks for (docs/22 §3). A proposal only: nothing happens here."""

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import date, datetime, time
from decimal import Decimal
from enum import StrEnum
from itertools import pairwise, product
from uuid import UUID

from core.command.domain.when import fold, moment, read_when
from core.command.domain.words import Fit, fit, is_common, words_of
from core.domain.money import InvalidAmountError, Money, vat_rate_on

# More of them means that the words are too general, so nobody is chosen.
MOST_ALIKE = 3
# why: each word is compared with every name; a pasted mail would take a second.
_MOST_WORDS = 8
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
    PERSON = "assignee"
    NUMBER = "number"


class Warned(StrEnum):
    HOLIDAY = "holiday"
    WEEKEND = "weekend"
    PAST = "past"
    AFTER_HOURS = "after_hours"
    # Part of a name or of a day says something else, so a person has to look first.
    UNSURE = "unsure"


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
class Alias:
    """Another name of a customer: a short one, or of a person who works there."""

    name: str
    # Of this person. A customer has their own.
    phone: str = ""
    is_person: bool = False


@dataclass(frozen=True, slots=True)
class Named:
    """A customer or a colleague, with every name that points at them."""

    id: UUID
    name: str
    also: tuple[Alias, ...] = ()
    phone: str = ""
    line: str = ""


@dataclass(frozen=True, slots=True)
class Meant:
    """Who fits, and which person there, when a sentence names one."""

    who: Named
    fit: Fit
    person: Alias | None = None
    # False when two people there are called the same.
    is_sure: bool = True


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
    # Named in the sentence, on the side of the customer.
    person: str = ""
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
    customers: Sequence[Meant | None] = _customers(title, world)
    if not customers:
        if verb.about_customer:
            return []
        customers = (None,)
    is_too_many = len(people) * len(customers) > MOST_ALIKE
    if is_too_many:
        # Leaving some of the pairs out would hide a customer without a word.
        people = (None,)
    at = moment(when, world.now, world.opens if verb.usual is Usual.OPENING else world.closes)
    common = Proposal(
        kind=verb.kind,
        text=title,
        at=at,
        warning=_warning(at, world) if when.is_clear else Warned.UNSURE,
        needs=(Need.PERSON,) if is_too_many else (),
    )
    return [
        replace(_about(verb, common, meant), assignee=person)
        for meant, person in product(customers, people)
    ]


def _about(verb: Verb, proposal: Proposal, meant: Meant | None) -> Proposal:
    lacks = {Need.TEXT: not proposal.text, Need.TIME: proposal.at is None}
    if meant:
        is_only_a_name = len(meant.fit.words) == len(proposal.text.split())
        is_sure = meant.is_sure and not _is_somebody_else(proposal.text, meant, verb)
        lacks[Need.TEXT] = False
        proposal = replace(
            proposal,
            text="" if is_only_a_name else proposal.text,
            customer=meant.who,
            person=meant.person.name if meant.person else "",
            warning=proposal.warning if is_sure else Warned.UNSURE,
            number=(meant.person or meant.who).phone if verb.about_customer else "",
        )
        lacks[Need.NUMBER] = not proposal.number
    lacking = tuple(need for need in verb.needs if lacks.get(need))
    return replace(proposal, needs=(*lacking, *proposal.needs))


def _is_somebody_else(title: str, meant: Meant, verb: Verb) -> bool:
    """ "Marka Nowaka" when we know only "Marek Zmyślony": the word next to the name differs."""
    parts = title.split()
    is_known = [bool({*words_of(part)} & meant.fit.words) for part in parts]
    return any(
        known != is_next_known
        and _is_a_name(parts[at + 1] if known else parts[at], needs_capital=not verb.about_customer)
        for at, (known, is_next_known) in enumerate(pairwise(is_known))
    )


def _is_a_name(part: str, *, needs_capital: bool) -> bool:
    return bool(words_of(part)) and (part[:1].isupper() or not needs_capital)


def _warning(at: datetime | None, world: World) -> Warned | None:
    if at is None:
        return None
    if at <= world.now:
        return Warned.PAST
    is_open = world.opens <= at.time() <= world.closes
    return world.warning_on(at.date()) or (None if is_open else Warned.AFTER_HOURS)


def _case(text: str, world: World) -> Proposal:
    """Without a verb it is something to write down. One word that we know is a question."""
    customers = _customers(text, world)
    customer = customers[0].who if len(customers) == 1 else None
    is_question = bool(customers) and " " not in text
    return Proposal(kind=Kind.SEARCH if is_question else Kind.DRAFT, text=text, customer=customer)


def _customers(text: str, world: World) -> list[Meant]:
    words = words_of(text)[:_MOST_WORDS]
    if all(is_common(word) for word in words):
        return []
    return _best(words, world.customers(words))


def _best(words: tuple[str, ...], known: Sequence[Named]) -> list[Meant]:
    """Those who fit the best, unless there are too many of them."""
    meant = [_meant(words, one) for one in known]
    most = max((one.fit.points for one in meant), default=0)
    best = [one for one in meant if one.fit.points == most] if most else []
    return best if len(best) <= MOST_ALIKE else []


def _meant(words: tuple[str, ...], who: Named) -> Meant:
    whole = fit(words, who.name, *(one.name for one in who.also))
    of_place = fit(words, who.name, *(one.name for one in who.also if not one.is_person))
    named = [
        (one, points)
        for one in who.also
        # A company called like its owner is still the company.
        if one.is_person and (points := fit(words, one.name)).words - of_place.words
    ]
    if not named:
        return Meant(who, whole)
    most = max(points.points for _, points in named)
    people = [one for one, points in named if points.points == most]
    return Meant(who, whole, people[0], is_sure=len(people) == 1)


def _somebody(text: str, colleagues: Sequence[Named]) -> tuple[Sequence[Named | None], str]:
    """ "Dla Pawła" may be a colleague; if it is not, it stays in the text."""
    for found in _FOR.finditer(fold(text)):
        # First with the surname, then without it.
        for last in (2, 1):
            words = words_of(text[found.start(1) : found.end(last)]) if found[last] else ()
            best = _best(words, colleagues) if words else []
            if best and len(best[0].fit.words) == len(words):
                rest = f"{text[: found.start()]} {text[found.end(last) :]}"
                return [one.who for one in best], rest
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
        # why: counted on numbers, because Money has a limit and 100 times more would not fit.
        if found[2] == "netto":
            vat = Money(given.amount * rate / 100)
            return Amount(given, vat, given + vat)
        net = Money(given.amount * 100 / (rate + 100))
        return Amount(net, given - net, given)
    except InvalidAmountError:
        return None
