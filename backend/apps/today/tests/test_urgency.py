"""Every row of the table in docs/17-wyglad.md §6 (step 1.9, KA 1)."""

from calendar import Day
from datetime import datetime, time
from itertools import pairwise

import pytest

from apps.today.domain.urgency import Situation, Waiting, What, most_urgent, place, urgency
from core.calendar.business_calendar import COMPANY_ZONE, BusinessCalendar, WorkingHours

WEEK = frozenset(Day) - {Day.SATURDAY, Day.SUNDAY}
WORK_DAYS = BusinessCalendar(WorkingHours(time(9), time(17), WEEK))


def moment(day: int, hour: int, minute: int = 0) -> datetime:
    """January 2027: the 14th is a Thursday, the 15th a Friday, the 18th a Monday."""
    return datetime(2027, 1, day, hour, minute, tzinfo=COMPANY_ZONE)


NOW = moment(14, 10)


def term(until: datetime) -> Waiting:
    return Waiting(What.TERM, until)


def fault(until: datetime, since: datetime = NOW) -> Waiting:
    return Waiting(What.ANSWER_TO_FAULT, until, since)


def inquiry(since: datetime, until: datetime) -> Waiting:
    return Waiting(What.ANSWER, until, since)


TABLE = [
    # A term that has passed: a step, a task, a word given to a customer and an answer.
    (term(moment(14, 9, 59)), NOW, 1.0, Situation.LATE),
    (term(NOW), NOW, 1.0, Situation.LATE),
    (term(moment(11, 12)), NOW, 1.0, Situation.LATE),
    (fault(moment(14, 9, 30)), NOW, 1.0, Situation.LATE),
    (inquiry(moment(13, 9), moment(14, 9, 30)), NOW, 1.0, Situation.LATE),
    # A fault that nobody has answered yet, however far the term is.
    (fault(moment(14, 11)), NOW, 0.9, Situation.FAULT),
    (fault(moment(18, 11)), NOW, 0.9, Situation.FAULT),
    # Less than two hours of work left. After hours no work is left at all.
    (term(moment(14, 11, 59)), NOW, 0.9, Situation.SOON),
    (term(moment(14, 12)), NOW, 0.7, Situation.TODAY),
    (term(moment(14, 20)), moment(14, 16), 0.9, Situation.SOON),
    # An inquiry: from a half to one, along the time promised for the line.
    (inquiry(NOW, moment(14, 11)), NOW, 0.5, Situation.ANSWER),
    (inquiry(moment(14, 9, 30), moment(14, 10, 30)), NOW, 0.75, Situation.ANSWER),
    # A night and a weekend are not time in which we could have answered.
    (inquiry(moment(15, 16), moment(18, 10)), moment(18, 9), 0.75, Situation.ANSWER),
    (term(moment(14, 17)), NOW, 0.7, Situation.TODAY),
    (Waiting(What.DRAFT, NOW), NOW, 0.7, Situation.DRAFT),
    (term(moment(15, 9)), NOW, 0.4, Situation.TOMORROW),
    (term(moment(15, 23)), NOW, 0.4, Situation.TOMORROW),
    # On Friday "tomorrow" is Monday, or the work of Monday would come as a surprise.
    (term(moment(18, 9)), moment(15, 10), 0.4, Situation.TOMORROW),
    (term(moment(16, 9)), moment(15, 10), 0.4, Situation.TOMORROW),
]


@pytest.mark.parametrize(("waiting", "now", "value", "situation"), TABLE)
def test_table_of_urgency(
    waiting: Waiting, now: datetime, value: float, situation: Situation
) -> None:
    counted = urgency(waiting, now=now, calendar=WORK_DAYS)

    assert counted is not None
    assert counted.value == pytest.approx(value)
    assert counted.situation is situation


def test_term_after_tomorrow_is_not_for_today() -> None:
    assert urgency(term(moment(18, 9)), now=NOW, calendar=WORK_DAYS) is None


def test_inquiry_only_grows_until_the_promised_time() -> None:
    since, until = moment(14, 9), moment(15, 9)
    hours = [moment(14, hour) for hour in range(9, 18)]

    found = [urgency(inquiry(since, until), now=at, calendar=WORK_DAYS) for at in hours]
    values = [one.value for one in found if one]

    assert len(values) == len(hours)
    assert values[0] == 0.5
    assert max(values) <= 1
    assert all(earlier <= later for earlier, later in pairwise(values))
    assert values[1] > values[0]


def test_equally_urgent_go_by_the_term() -> None:
    late, later, today, tomorrow = (
        moment(14, 9),
        moment(14, 9, 30),
        moment(14, 15),
        moment(15, 9),
    )

    def order(until: datetime) -> tuple[float, datetime]:
        counted = urgency(term(until), now=NOW, calendar=WORK_DAYS)
        assert counted is not None
        return place(counted, until)

    assert sorted([tomorrow, today, later, late], key=order) == [late, later, today, tomorrow]


def test_the_more_urgent_of_two_reasons_counts() -> None:
    """A case waits for an answer and has a next step as well."""
    late_step = term(moment(14, 9))

    found = most_urgent([inquiry(NOW, moment(15, 10)), late_step], now=NOW, calendar=WORK_DAYS)

    assert found is not None
    assert found[0] == late_step


def test_nothing_waits() -> None:
    assert most_urgent([term(moment(20, 9))], now=NOW, calendar=WORK_DAYS) is None
