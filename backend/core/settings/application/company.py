"""When the company works. Every deadline is counted with it (docs/05 §7)."""

from calendar import Day
from datetime import time

from core.calendar.business_calendar import BusinessCalendar, InvalidWorkingHoursError, WorkingHours
from core.domain.clock import Clock
from core.settings.application.queries import current
from core.settings.registry import InvalidSettingError, SettingKey

_WEEK = {day.value + 1: day for day in Day}


def _read_hours(stored: object) -> WorkingHours:
    """`{"opens": "09:00", "closes": "17:00", "days": [1, 2, 3, 4, 5]}`, Monday being 1."""
    match stored:
        case {"opens": str(opens), "closes": str(closes), "days": list(days), **others} if (
            not others and all(type(day) is int and day in _WEEK for day in days)
        ):
            try:
                return WorkingHours(
                    _read_time(opens), _read_time(closes), frozenset(_WEEK[day] for day in days)
                )
            except (ValueError, InvalidWorkingHoursError) as error:
                raise InvalidSettingError(value=stored) from error
        case _:
            raise InvalidSettingError(value=stored)


def _read_time(text: str) -> time:
    read = time.fromisoformat(text)
    if read.tzinfo:
        # why: these are hours on the clock of the company, not of another zone.
        raise ValueError(text)
    return read


WORKING_HOURS = SettingKey(
    key="company.working_hours",
    description="Godziny i dni pracy firmy",
    start=WorkingHours(
        time(9),
        time(17),
        frozenset({Day.MONDAY, Day.TUESDAY, Day.WEDNESDAY, Day.THURSDAY, Day.FRIDAY}),
    ),
    read=_read_hours,
)


def company_calendar(clock: Clock) -> BusinessCalendar:
    return BusinessCalendar(current(WORKING_HOURS, clock))
