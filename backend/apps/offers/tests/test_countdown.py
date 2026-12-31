"""How long the owner still has (KA 5 of step 1.15). The clock of the company, winter time."""

from datetime import datetime, time, timedelta
from functools import partial

import pytest

from apps.offers.domain.countdown import Countdown, Reached, Step
from core.calendar.business_calendar import BusinessCalendar, WorkingHours

WEEK = frozenset(range(5))
CALENDAR = BusinessCalendar(WorkingHours(time(9), time(17), WEEK))  # type: ignore[arg-type]  # why: `Day` is an `IntEnum`
ASKED, HALF, SOON, LAST, OVERDUE = Step


def at(moment: str) -> datetime:
    return datetime.fromisoformat(f"2027-01-{moment}:00+01:00")


def steps(asked: str, due: str, *, is_exact: bool = False) -> Countdown:
    return Countdown(
        asked_at=at(asked),
        due_at=at(due),
        working=CALENDAR.add_working_minutes,
        is_exact=is_exact,
        soon=15,
        last=5,
        every=30,
    )


# Thursday the 14th; the 16th and 17th are a weekend.
CASES = {
    "a common hour": (
        steps("14T10:00", "14T11:00"),
        {
            "14T10:00": (ASKED, 0),
            "14T10:29": (ASKED, 0),
            "14T10:30": (HALF, 0),
            "14T10:44": (HALF, 0),
            "14T10:45": (SOON, 0),
            "14T10:54": (SOON, 0),
            "14T10:55": (LAST, 0),
            "14T10:59": (LAST, 0),
            "14T11:00": (OVERDUE, 0),
            "14T11:29": (OVERDUE, 0),
            "14T11:30": (OVERDUE, 1),
            "14T12:00": (OVERDUE, 2),
        },
    ),
    "less than a quarter": (
        steps("14T10:00", "14T10:10"),
        {"14T10:00": (SOON, 0), "14T10:05": (LAST, 0), "14T10:10": (OVERDUE, 0)},
    ),
    "a few minutes": (steps("14T10:00", "14T10:04"), {"14T10:00": (LAST, 0)}),
    "already late": (steps("14T10:00", "14T09:40"), {"14T10:00": (OVERDUE, 0)}),
    "half would come after the quarter": (
        steps("14T10:00", "14T10:20"),
        {"14T10:04": (ASKED, 0), "14T10:05": (SOON, 0), "14T10:10": (SOON, 0)},
    ),
    "over a night": (
        steps("14T16:00", "15T10:00"),
        {
            "14T16:59": (ASKED, 0),
            "14T23:00": (HALF, 0),
            "15T09:44": (HALF, 0),
            "15T09:45": (SOON, 0),
        },
    ),
    "over a weekend": (
        steps("15T16:30", "18T09:30"),
        {
            "15T16:59": (ASKED, 0),
            "17T12:00": (HALF, 0),
            "18T09:15": (SOON, 0),
            "18T09:25": (LAST, 0),
        },
    ),
    "asked at night": (
        steps("14T22:00", "15T10:00"),
        {"15T09:29": (ASKED, 0), "15T09:30": (HALF, 0), "15T09:45": (SOON, 0)},
    ),
    "late over a night": (
        steps("14T16:00", "14T16:50"),
        {"14T16:50": (OVERDUE, 0), "15T09:19": (OVERDUE, 0), "15T09:20": (OVERDUE, 1)},
    ),
    "the hour that the customer has given": (
        steps("14T16:00", "14T20:00", is_exact=True),
        {
            "14T17:59": (ASKED, 0),
            "14T18:00": (HALF, 0),
            "14T19:45": (SOON, 0),
            "14T20:00": (OVERDUE, 0),
            # Afterwards nobody is woken up.
            "15T09:29": (OVERDUE, 0),
            "15T09:30": (OVERDUE, 1),
        },
    ),
}


@pytest.mark.parametrize("name", CASES)
def test_step_reached_at_each_moment(name: str) -> None:
    countdown, expected = CASES[name]

    seen = {moment: countdown.reached(at(moment)) for moment in expected}

    assert seen == {moment: Reached(*step) for moment, step in expected.items()}


def test_steps_come_only_in_one_order() -> None:
    countdown, start = steps("14T16:30", "15T09:50"), at("14T16:30")

    seen = [countdown.reached(start + timedelta(minutes=one)) for one in range(0, 24 * 60, 7)]

    assert seen == sorted(seen, key=lambda one: one.order)


def test_settings_that_exclude_each_other_leave_the_later_step() -> None:
    countdown = partial(steps, "14T10:00", "14T11:00")()
    wrong = Countdown(
        asked_at=countdown.asked_at,
        due_at=countdown.due_at,
        working=countdown.working,
        is_exact=False,
        soon=5,
        last=15,
        every=30,
    )

    assert wrong.reached(at("14T10:45")) == Reached(LAST)
    assert wrong.reached(at("14T10:56")) == Reached(LAST)
