from datetime import datetime

import pytest

from apps.today.practice.moments import PracticeDay, When, days_ago, in_days, in_minutes
from core.calendar.business_calendar import COMPANY_ZONE
from core.settings.application.company import company_calendar

pytestmark = pytest.mark.django_db


def at(month: int, day: int, hour: int, minute: int = 0, year: int = 2027) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=COMPANY_ZONE)


@pytest.mark.parametrize(
    ("now", "when", "expected"),
    [
        pytest.param(at(1, 15, 10), in_days(1, 9), at(1, 18, 9), id="over the weekend"),
        pytest.param(at(1, 18, 10), days_ago(1, 9), at(1, 15, 9), id="back over the weekend"),
        pytest.param(at(1, 5, 10), in_days(1, 9), at(1, 7, 9), id="over Epiphany"),
        pytest.param(at(1, 7, 10), days_ago(1, 9), at(1, 5, 9), id="back over Epiphany"),
        pytest.param(at(1, 14, 10), in_minutes(60), at(1, 14, 11), id="the same day"),
        pytest.param(at(1, 16, 10), in_minutes(60), at(1, 18, 10), id="from a closed Saturday"),
    ],
)
def test_terms_follow_the_calendar_of_the_company(
    now: datetime, when: When, expected: datetime
) -> None:
    assert when(PracticeDay(now, company_calendar())) == expected
