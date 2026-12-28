"""How long a computer left alone stays logged in (docs/05 §1). The owner decides, within limits."""

from collections.abc import Iterator
from dataclasses import replace
from datetime import timedelta
from typing import Protocol

import pytest
import time_machine

from core.actions.application.context import Context
from core.auth.application import session_time
from core.auth.application.session_time import IDLE_MINUTES
from core.auth.tests.browser import logged_in
from core.auth.tests.builders import NOW, staff
from core.calendar.clock import SystemClock
from core.domain.ids import new_id
from core.permissions.roles import Role
from core.settings.application.commands import change_setting
from core.settings.registry import InvalidSettingError, whole_number

pytestmark = pytest.mark.django_db

LOOK = "/api/v1/me/preferences"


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


def test_shortest_time_counts_from_the_last_click(time: Clock) -> None:
    allow(15)
    browser = logged_in(staff())[0]
    time.shift(timedelta(minutes=4))
    assert browser.is_logged_in()

    time.shift(timedelta(minutes=14))
    assert browser.is_logged_in()
    time.shift(timedelta(minutes=16))

    assert not browser.is_logged_in()


def test_question_of_the_page_server_does_not_prolong_the_session(time: Clock) -> None:
    """The browser never sees that answer, so it would keep the cookie with the old time."""
    allow(30)
    browser = logged_in(staff())[0]
    time.shift(timedelta(minutes=20))
    asked = browser.get(LOOK, headers={"X-Session-Prolong": "no"})
    assert asked.status_code == 200
    assert "sessionid" not in asked.cookies

    own = browser.get(LOOK)

    assert own.cookies["sessionid"]["max-age"] == timedelta(minutes=30).total_seconds()


def test_questions_of_the_page_server_alone_do_not_keep_the_session(time: Clock) -> None:
    allow(30)
    browser = logged_in(staff())[0]
    for _ in range(2):
        time.shift(timedelta(minutes=14))
        browser.get(LOOK, headers={"X-Session-Prolong": "no"})
    time.shift(timedelta(minutes=3))

    refused = browser.get(LOOK, headers={"X-Session-Prolong": "no"})

    assert refused.status_code == 401


def test_longest_time_does_not_reach_past_the_working_day(time: Clock) -> None:
    allow(240)
    browser = logged_in(staff())[0]
    for _ in range(3):
        time.shift(timedelta(hours=3, minutes=55))
        assert browser.is_logged_in()

    time.shift(timedelta(minutes=16))

    assert not browser.is_logged_in()


@pytest.mark.parametrize("minutes", [0, 14, 241, "30", None])
def test_nobody_can_turn_the_limit_off(minutes: object) -> None:
    with pytest.raises(InvalidSettingError):
        allow(minutes)


def test_value_that_no_longer_fits_the_code_means_the_shortest_time(
    time: Clock, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An error here would lock out everybody, also the owner who could repair the value."""
    allow(240)
    narrower = replace(IDLE_MINUTES, read=whole_number(15, 60))
    monkeypatch.setattr(session_time, "IDLE_MINUTES", narrower)

    browser = logged_in(staff())[0]
    time.shift(timedelta(minutes=14))
    assert browser.is_logged_in()
    time.shift(timedelta(minutes=16))

    assert not browser.is_logged_in()
