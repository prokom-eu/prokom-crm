import json
from calendar import Day
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from core.calendar.business_calendar import (
    COMPANY_ZONE,
    BusinessCalendar,
    InvalidWorkingHoursError,
    NegativeTimeError,
    WorkingHours,
    company_day,
)
from core.calendar.holidays import UnknownHolidaysError, polish_holidays
from core.domain.clock import NaiveDatetimeError

VECTORS = Path(__file__).resolve().parents[4] / "shared" / "test-vectors"
MONDAY_TO_FRIDAY = frozenset(
    {Day.MONDAY, Day.TUESDAY, Day.WEDNESDAY, Day.THURSDAY, Day.FRIDAY},
)
DAYS = {"mon-fri": MONDAY_TO_FRIDAY}


def cases(name: str) -> list[Any]:
    lines = (VECTORS / name).read_text(encoding="utf-8").splitlines()
    return [pytest.param(case := json.loads(line), id=case["why"]) for line in lines if line]


def hours(opens: str, closes: str, days: frozenset[Day] = MONDAY_TO_FRIDAY) -> WorkingHours:
    return WorkingHours(time.fromisoformat(opens), time.fromisoformat(closes), days)


def at(text: str) -> datetime:
    """A moment on the clock in the company."""
    return datetime.fromisoformat(text).replace(tzinfo=COMPANY_ZONE)


OFFICE = BusinessCalendar(hours("09:00", "17:00"))


@pytest.mark.parametrize("case", cases("workdays-business-days.jsonl"))
def test_business_days_from_the_shared_cases(case: dict[str, Any]) -> None:
    due = OFFICE.add_business_days(date.fromisoformat(case["start"]), case["add_business_days"])

    assert due == date.fromisoformat(case["expected"])


@pytest.mark.parametrize("case", cases("workdays-working-minutes.jsonl"))
def test_working_minutes_from_the_shared_cases(case: dict[str, Any]) -> None:
    given = case["hours"]
    calendar = BusinessCalendar(hours(given["open"], given["close"], DAYS[given["days"]]))

    due = calendar.add_working_minutes(at(case["start"]), case["add_working_minutes"])

    assert due == at(case["expected"])
    # And back: as much work is between the two moments as was added.
    assert calendar.working_minutes_between(at(case["start"]), due) == case["add_working_minutes"]


def test_no_work_between_a_moment_and_an_earlier_one() -> None:
    start, end = at("2027-01-14T12:00"), at("2027-01-14T10:00")

    assert OFFICE.working_minutes_between(start, end) == 0
    assert OFFICE.working_minutes_between(start, start) == 0


def test_holidays_of_2027_match_the_shared_list() -> None:
    listed = json.loads((VECTORS / "holidays-2027.json").read_text(encoding="utf-8"))["holidays"]

    assert polish_holidays(2027) == {date.fromisoformat(day) for day in listed}


@pytest.mark.parametrize(("year", "is_free"), [(2024, False), (2025, True)])
def test_christmas_eve_is_free_since_2025(year: int, is_free: bool) -> None:
    assert (date(year, 12, 24) in polish_holidays(year)) is is_free


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (date(2027, 1, 5), True),
        (date(2027, 1, 6), False),
        (date(2027, 1, 9), False),
        (date(2027, 1, 10), False),
    ],
)
def test_business_day_is_neither_a_weekend_nor_a_holiday(day: date, expected: bool) -> None:
    assert OFFICE.is_business_day(day) is expected


def test_moment_from_another_zone_is_counted_on_the_company_clock() -> None:
    """In winter 15:30 UTC is 16:30 in the company, half an hour before closing."""
    due = OFFICE.add_working_minutes(datetime(2027, 1, 14, 15, 30, tzinfo=UTC), 60)

    assert due == at("2027-01-15T09:30")
    assert due.tzinfo is COMPANY_ZONE


def test_late_evening_in_utc_is_already_the_next_day_in_the_company() -> None:
    due = OFFICE.add_working_minutes(datetime(2027, 6, 14, 22, 30, tzinfo=UTC), 30)

    assert due == at("2027-06-15T09:30")


def test_moment_without_a_zone_is_rejected() -> None:
    with pytest.raises(NaiveDatetimeError):
        OFFICE.add_working_minutes(datetime(2027, 1, 14, 9, 0), 60)  # noqa: DTZ001 why: on purpose


def test_moment_given_instead_of_a_day_is_rejected() -> None:
    """A datetime is a date to Python, but never equals a holiday, so holidays would be lost."""
    epiphany = at("2027-01-06T10:00")

    with pytest.raises(TypeError):
        OFFICE.is_business_day(epiphany)
    with pytest.raises(TypeError):
        OFFICE.add_business_days(epiphany, 0)


def test_day_in_the_company_may_be_later_than_in_utc() -> None:
    assert company_day(datetime(2027, 1, 14, 23, 30, tzinfo=UTC)) == date(2027, 1, 15)


def test_day_of_a_moment_without_a_zone_is_unknown() -> None:
    with pytest.raises(NaiveDatetimeError):
        company_day(datetime(2027, 1, 14, 23, 30))  # noqa: DTZ001 why: on purpose


@pytest.mark.parametrize("year", [1924, 2101])
def test_year_without_known_holidays_is_rejected(year: int) -> None:
    """The library would call every day of it a working day."""
    with pytest.raises(UnknownHolidaysError) as caught:
        polish_holidays(year)

    assert caught.value.details == {"year": year}


def test_absurd_deadline_ends_with_an_error_instead_of_a_long_count() -> None:
    with pytest.raises(UnknownHolidaysError):
        OFFICE.add_business_days(date(2027, 1, 14), 10**9)
    with pytest.raises(UnknownHolidaysError):
        OFFICE.add_working_minutes(at("2027-01-14T09:00"), 10**9)


def test_no_minutes_to_add_leave_the_moment_unchanged() -> None:
    assert OFFICE.add_working_minutes(at("2027-06-19T12:00"), 0) == at("2027-06-19T12:00")


def test_time_can_only_be_added() -> None:
    with pytest.raises(NegativeTimeError):
        OFFICE.add_business_days(date(2027, 1, 14), -1)
    with pytest.raises(NegativeTimeError):
        OFFICE.add_working_minutes(at("2027-01-14T09:00"), -1)


@pytest.mark.parametrize(
    ("start", "real_minutes"), [("2027-10-31T00:00", 7 * 60), ("2028-03-26T00:00", 5 * 60)]
)
def test_night_of_the_clock_change_has_its_real_length(start: str, real_minutes: int) -> None:
    """A night shift until 6:00 lasts seven hours in October and five in March."""
    nights = BusinessCalendar(hours("00:00", "06:00", frozenset({Day.SUNDAY})))

    due = nights.add_working_minutes(at(start), real_minutes)

    assert due == at(start) + timedelta(hours=6)


def test_saturday_counts_only_when_the_company_works_then() -> None:
    six_days = BusinessCalendar(hours("09:00", "17:00", MONDAY_TO_FRIDAY | {Day.SATURDAY}))

    assert six_days.add_working_minutes(at("2027-06-18T16:30"), 60) == at("2027-06-19T09:30")
    assert six_days.add_business_days(date(2027, 6, 18), 1) == date(2027, 6, 21)


@pytest.mark.parametrize(("opens", "closes"), [("17:00", "09:00"), ("09:00", "09:00")])
def test_company_must_close_after_it_opens(opens: str, closes: str) -> None:
    with pytest.raises(InvalidWorkingHoursError):
        hours(opens, closes)


@pytest.mark.parametrize("days", [frozenset(), frozenset({7}), frozenset({"mon"})])
def test_company_must_work_on_real_days_of_the_week(days: Any) -> None:
    with pytest.raises(InvalidWorkingHoursError):
        hours("09:00", "17:00", days)


def test_company_works_on_warsaw_time() -> None:
    assert ZoneInfo("Europe/Warsaw") == COMPANY_ZONE
