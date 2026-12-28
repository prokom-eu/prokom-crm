"""How long a computer left alone stays logged in (docs/05 §1). The owner decides, within limits."""

from collections.abc import Iterator
from datetime import timedelta
from typing import Protocol

import pytest
import time_machine

from core.actions.application.context import Context
from core.auth.application.session_time import IDLE_MINUTES
from core.auth.tests.browser import logged_in
from core.auth.tests.builders import NOW, staff
from core.calendar.clock import SystemClock
from core.domain.ids import new_id
from core.permissions.roles import Role
from core.settings.application.commands import change_setting
from core.settings.registry import InvalidSettingError

pytestmark = pytest.mark.django_db


class Clock(Protocol):
    def shift(self, delta: timedelta) -> None: ...


@pytest.fixture(autouse=True)
def time() -> Iterator[Clock]:
    with time_machine.travel(NOW, tick=False) as coordinates:
        yield coordinates


def allow(minutes: object) -> None:
    owner = staff("szef@example.test", role=Role.OWNER)
    ctx = Context.for_person(owner, clock=SystemClock(), idempotency_key=str(new_id()))
    change_setting(ctx, key=IDLE_MINUTES.key, value=minutes)


def test_shorter_time_ends_a_session_left_alone(time: Clock) -> None:
    allow(30)
    browser = logged_in(staff())[0]
    time.shift(timedelta(minutes=29))
    assert browser.is_logged_in()

    time.shift(timedelta(minutes=31))

    assert not browser.is_logged_in()


def test_shorter_time_works_also_for_sessions_already_open(
    time: Clock,
) -> None:
    browser = logged_in(staff())[0]

    allow(30)
    time.shift(timedelta(minutes=31))

    assert not browser.is_logged_in()


def test_longer_time_does_not_reach_past_the_working_day(time: Clock) -> None:
    allow(720)
    browser = logged_in(staff())[0]
    time.shift(timedelta(hours=11))
    assert browser.is_logged_in()

    time.shift(timedelta(hours=1, seconds=1))

    assert not browser.is_logged_in()


@pytest.mark.parametrize("minutes", [0, 14, 721, "30", None])
def test_nobody_can_turn_the_limit_off(minutes: object) -> None:
    with pytest.raises(InvalidSettingError):
        allow(minutes)
