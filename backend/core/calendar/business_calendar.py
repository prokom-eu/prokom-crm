"""Business days and working hours of the company (docs/05 §7).

Deadlines of rules are counted only here. The cases live in shared/test-vectors/workdays-*.jsonl.
"""

from calendar import Day
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from core.calendar.holidays import polish_holidays
from core.domain.clock import require_zone
from core.domain.errors import DomainError

COMPANY_ZONE = ZoneInfo("Europe/Warsaw")
_ONE_DAY = timedelta(days=1)


class InvalidWorkingHoursError(DomainError, code="invalid_working_hours"):
    """The company closes before it opens, or never works at all."""


class NegativeTimeError(DomainError, code="negative_time"):
    """Deadlines are counted forward only."""


@dataclass(frozen=True, slots=True)
class WorkingHours:
    """When the company works. Holidays are free also on these days."""

    opens: time
    closes: time
    days: frozenset[Day]

    def __post_init__(self) -> None:
        # why: without a working day the search for a deadline would never end.
        works = bool(self.days) and self.days <= frozenset(Day)
        if self.closes <= self.opens or not works:
            raise InvalidWorkingHoursError(opens=self.opens, closes=self.closes, days=self.days)


@dataclass(frozen=True, slots=True)
class BusinessCalendar:
    hours: WorkingHours

    def is_business_day(self, day: date) -> bool:
        """Monday to Friday without holidays, whatever the working hours are."""
        _require_day(day)
        return day.weekday() < Day.SATURDAY and not _is_holiday(day)

    def add_business_days(self, start: date, count: int) -> date:
        _require_day(start)
        _require_not_negative(count)
        day = start
        while count:
            day += _ONE_DAY
            count -= self.is_business_day(day)
        return day

    def add_working_minutes(self, start: datetime, count: int) -> datetime:
        """The moment when this much working time has passed, on the clock of the company."""
        _require_not_negative(count)
        first_day = company_day(start)
        remaining = timedelta(minutes=count)
        # why: counted in UTC, because an hour is missing or doubled when the clocks change.
        moment = start.astimezone(UTC)
        shifts = self._shifts_from(first_day)
        while remaining:
            opening, closing = next(shifts)
            begin = max(moment, opening)
            if begin < closing:
                worked = min(remaining, closing - begin)
                moment = begin + worked
                remaining -= worked
        return moment.astimezone(COMPANY_ZONE)

    def working_minutes_between(self, start: datetime, end: datetime) -> int:
        """Whole minutes of work from one moment to a later one; none when it is not later."""
        total = timedelta()
        for opening, closing in self._shifts_from(company_day(start)):
            if opening >= end:
                break
            total += max(min(end, closing) - max(start, opening), timedelta())
        return total // timedelta(minutes=1)

    def _shifts_from(self, day: date) -> Iterator[tuple[datetime, datetime]]:
        while True:
            if day.weekday() in self.hours.days and not _is_holiday(day):
                yield _in_utc(day, self.hours.opens), _in_utc(day, self.hours.closes)
            day += _ONE_DAY


def company_day(moment: datetime) -> date:
    """The date in the company. Around midnight it differs from the date in UTC."""
    require_zone(moment)
    return moment.astimezone(COMPANY_ZONE).date()


def _is_holiday(day: date) -> bool:
    return day in polish_holidays(day.year)


def _in_utc(day: date, hour: time) -> datetime:
    return datetime.combine(day, hour, COMPANY_ZONE).astimezone(UTC)


def _require_day(day: date) -> None:
    # why: a datetime passes for a date, but never equals a holiday, so holidays would be lost.
    if isinstance(day, datetime):
        raise TypeError(type(day))


def _require_not_negative(count: int) -> None:
    if count < 0:
        raise NegativeTimeError(count=count)
