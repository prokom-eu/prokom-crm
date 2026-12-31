"""Moments of the practice day, always counted from now, so the day never gets old in the file."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from core.calendar.business_calendar import COMPANY_ZONE, BusinessCalendar, company_day


@dataclass(frozen=True, slots=True)
class PracticeDay:
    now: datetime
    calendar: BusinessCalendar


type When = Callable[[PracticeDay], datetime]


def minutes_ago(count: int) -> When:
    return lambda day: day.now - timedelta(minutes=count)


def days_ago(count: int, hour: int, minute: int = 0) -> When:
    """On an earlier business day; also when today is a holiday."""

    def moment(day: PracticeDay) -> datetime:
        return _at(_business_day_before(day, count), hour, minute)

    return moment


def in_minutes(count: int) -> When:
    """In this much working time: today, or after a closed door the next business day."""
    return lambda day: day.calendar.add_working_minutes(day.now, count)


def in_days(count: int, hour: int, minute: int = 0) -> When:
    def moment(day: PracticeDay) -> datetime:
        return _at(day.calendar.add_business_days(company_day(day.now), count), hour, minute)

    return moment


def _business_day_before(day: PracticeDay, count: int) -> date:
    found = company_day(day.now)
    while count:
        found -= timedelta(days=1)
        count -= day.calendar.is_business_day(found)
    return found


def _at(day: date, hour: int, minute: int) -> datetime:
    return datetime.combine(day, time(hour, minute), COMPANY_ZONE)
