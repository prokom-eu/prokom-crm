from datetime import datetime, time

import pytest

from core.actions.application.context import Context
from core.auth.tests.builders import CLOCK, staff
from core.calendar.business_calendar import COMPANY_ZONE
from core.permissions.roles import Role
from core.settings.application.commands import change_setting
from core.settings.application.company import WORKING_HOURS, company_calendar
from core.settings.registry import InvalidSettingError

pytestmark = pytest.mark.django_db
NINE_TO_FIVE = {"opens": "09:00", "closes": "17:00", "days": [1, 2, 3, 4, 5]}
# A Friday, half an hour before the end of the work.
FRIDAY = datetime(2027, 1, 15, 16, 30, tzinfo=COMPANY_ZONE)


def change(value: object) -> None:
    owner = staff("szef@example.test", role=Role.OWNER)
    ctx = Context.for_person(owner, clock=CLOCK, idempotency_key="k1")
    change_setting(ctx, key=WORKING_HOURS.key, value=value)


def test_company_works_nine_to_five_until_somebody_changes_it() -> None:
    assert WORKING_HOURS.read(NINE_TO_FIVE) == WORKING_HOURS.start
    assert company_calendar(CLOCK).add_working_minutes(FRIDAY, 60) == datetime(
        2027, 1, 18, 9, 30, tzinfo=COMPANY_ZONE
    )


def test_deadlines_follow_the_changed_hours() -> None:
    change({"opens": "08:00", "closes": "18:30", "days": [1, 2, 3, 4, 5, 6]})

    assert company_calendar(CLOCK).hours.closes == time(18, 30)
    assert company_calendar(CLOCK).add_working_minutes(FRIDAY, 60) == FRIDAY.replace(
        hour=17, minute=30
    )


@pytest.mark.parametrize(
    "wrong",
    [
        None,
        "09:00-17:00",
        {},
        NINE_TO_FIVE | {"opens": "17:00", "closes": "09:00"},
        NINE_TO_FIVE | {"opens": 9},
        NINE_TO_FIVE | {"opens": "9 rano"},
        NINE_TO_FIVE | {"opens": "09:00+02:00"},
        NINE_TO_FIVE | {"days": []},
        NINE_TO_FIVE | {"days": [0]},
        NINE_TO_FIVE | {"days": [8]},
        NINE_TO_FIVE | {"days": ["1"]},
        NINE_TO_FIVE | {"days": [True]},
        NINE_TO_FIVE | {"days": 5},
        NINE_TO_FIVE | {"break": "12:00"},
    ],
)
def test_hours_that_make_no_sense_are_refused(wrong: object) -> None:
    with pytest.raises(InvalidSettingError):
        change(wrong)
