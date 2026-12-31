"""Whom we help first (docs/17-wyglad.md §6). The screen only lays it out."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from core.calendar.business_calendar import BusinessCalendar, company_day

# From 0 to 1. A starting proposal, to be checked with the team.
_LATE = 1.0
_FAULT = 0.9
_SOON = 0.9
_TODAY = 0.7
_DRAFT = 0.7
_INQUIRY = 0.5
_TOMORROW = 0.4
_SOON_IS = 120  # minutes of work


class What(StrEnum):
    # The first answer to a customer whose thing does not work, and to everybody else.
    ANSWER_TO_FAULT = "ANSWER_TO_FAULT"
    ANSWER = "ANSWER"
    # The next step of a case, a task or a word given to a customer.
    TERM = "TERM"
    # A draft with the note "klient czeka dziś".
    DRAFT = "DRAFT"


class Situation(StrEnum):
    """The row of the table, which the screen says in words."""

    LATE = "LATE"
    FAULT = "FAULT"
    SOON = "SOON"
    ANSWER = "ANSWER"
    TODAY = "TODAY"
    DRAFT = "DRAFT"
    TOMORROW = "TOMORROW"


@dataclass(frozen=True, slots=True)
class Waiting:
    what: What
    until: datetime
    # When the customer asked; only for an answer.
    since: datetime | None = None


@dataclass(frozen=True, slots=True)
class Urgency:
    value: float
    situation: Situation


def urgency(waiting: Waiting, *, now: datetime, calendar: BusinessCalendar) -> Urgency | None:
    """None: not today's work and not tomorrow's."""
    if waiting.what is What.DRAFT:
        return Urgency(_DRAFT, Situation.DRAFT)
    if waiting.until <= now:
        return Urgency(_LATE, Situation.LATE)
    if waiting.what is What.ANSWER_TO_FAULT:
        return Urgency(_FAULT, Situation.FAULT)
    if waiting.what is What.ANSWER:
        return Urgency(_of_an_inquiry(waiting, now, calendar), Situation.ANSWER)
    return _of_a_term(waiting.until, now, calendar)


def most_urgent(
    waiting: Iterable[Waiting], *, now: datetime, calendar: BusinessCalendar
) -> tuple[Waiting, Urgency] | None:
    """One thing may wait for more than one reason, e.g. a case for an answer and its next step."""
    counted = [(one, urgency(one, now=now, calendar=calendar)) for one in waiting]
    known = [(one, found) for one, found in counted if found]
    return min(known, key=lambda pair: place(pair[1], pair[0].until), default=None)


def place(urgency: Urgency, until: datetime) -> tuple[float, datetime]:
    """What to sort by: equally urgent things go by their terms."""
    return -urgency.value, until


def _of_an_inquiry(waiting: Waiting, now: datetime, calendar: BusinessCalendar) -> float:
    since = waiting.since or now
    promised = calendar.working_minutes_between(since, waiting.until)
    used = calendar.working_minutes_between(since, now)
    return _INQUIRY + (_LATE - _INQUIRY) * (min(used / promised, 1.0) if promised else 1.0)


def _of_a_term(until: datetime, now: datetime, calendar: BusinessCalendar) -> Urgency | None:
    today, day = company_day(now), company_day(until)
    if day == today:
        is_soon = calendar.working_minutes_between(now, until) < _SOON_IS
        # why: a term after closing leaves the time to the end of work, so that counts.
        return Urgency(_SOON, Situation.SOON) if is_soon else Urgency(_TODAY, Situation.TODAY)
    # why: on Friday also the terms of the weekend and of Monday, or they would be a surprise.
    if day <= calendar.add_business_days(today, 1):
        return Urgency(_TOMORROW, Situation.TOMORROW)
    return None
