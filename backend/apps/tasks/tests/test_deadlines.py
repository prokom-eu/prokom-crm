"""When a reminder falls (KA 4 of step 1.5)."""

import json
from datetime import UTC, date, datetime, time
from typing import Any

import pytest
from django.conf import settings

from apps.tasks.domain.deadlines import business_days_after, days_after
from core.calendar.business_calendar import COMPANY_ZONE, BusinessCalendar
from core.settings.application.company import WORKING_HOURS

OFFICE = BusinessCalendar(WORKING_HOURS.start)
CASES = [
    json.loads(line)
    for line in (settings.BASE_DIR.parent / "shared/test-vectors/workdays-business-days.jsonl")
    .read_text(encoding="utf-8")
    .splitlines()
]


def evening(day: str) -> datetime:
    return datetime.combine(date.fromisoformat(day), time(21, 30), COMPANY_ZONE)


@pytest.mark.parametrize("case", CASES)
def test_call_falls_at_the_end_of_a_business_day(case: dict[str, Any]) -> None:
    due = business_days_after(OFFICE, evening(case["start"]), case["add_business_days"])

    assert due == datetime.combine(date.fromisoformat(case["expected"]), time(17), COMPANY_ZONE)


@pytest.mark.parametrize(
    ("won", "called"),
    [("2027-01-14", "2027-01-28"), ("2027-01-16", "2027-02-01"), ("2027-04-17", "2027-05-04")],
)
def test_nobody_calls_on_a_free_day(won: str, called: str) -> None:
    """On the day itself, from Saturday to Monday, and over the long weekend of May."""
    due = days_after(OFFICE, evening(won), 14)

    assert due == datetime.combine(date.fromisoformat(called), time(17), COMPANY_ZONE)


def test_after_midnight_it_is_already_the_next_day_of_the_company() -> None:
    """In UTC it is still Wednesday."""
    after_midnight = datetime.combine(date(2027, 1, 14), time(0, 30), COMPANY_ZONE)

    due = business_days_after(OFFICE, after_midnight.astimezone(UTC), 1)

    assert due == datetime.combine(date(2027, 1, 15), time(17), COMPANY_ZONE)
