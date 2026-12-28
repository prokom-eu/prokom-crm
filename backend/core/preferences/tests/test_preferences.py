"""How one person likes to see the panel (docs/17 §3)."""

from typing import Any

import pytest
import time_machine

from core.auth.tests.browser import Browser, logged_in
from core.auth.tests.builders import NOW, staff
from core.preferences.models import Preferences

pytestmark = pytest.mark.django_db
MINE = "/api/v1/me/preferences"
USUAL = {
    "theme": "system",
    "palette": "forest",
    "text_size": "normal",
    "menu_width": 340,
    "menu_collapsed": False,
}


def choose(browser: Browser, changes: dict[str, object]) -> Any:
    token = {"X-CSRFToken": browser.cookies["csrftoken"].value, "Origin": browser.origin}
    return browser.put(MINE, changes, format="json", headers=token)


def test_person_who_chose_nothing_sees_the_usual_look() -> None:
    browser, _ = logged_in(staff())

    assert browser.get(MINE).json() == USUAL
    assert not Preferences.objects.exists()


def test_choice_waits_on_every_device_of_the_person() -> None:
    anna = staff()
    chosen: dict[str, object] = {
        "theme": "dark",
        "palette": "north",
        "text_size": "largest",
        "menu_width": 420,
        "menu_collapsed": True,
    }

    with time_machine.travel(NOW, tick=False) as clock:
        computer, phone = logged_in(anna)
        answer = choose(computer, chosen)
        # One code works once, so the second device waits for the next one.
        clock.shift(31)
        tablet = Browser()
        tablet.log_in(anna, phone)
        seen = tablet.get(MINE)

    assert answer.status_code == 200
    assert answer.json() == seen.json() == chosen


def test_change_of_one_thing_keeps_what_another_device_chose() -> None:
    browser, _ = logged_in(staff())
    choose(browser, {"theme": "dark"})

    answer = choose(browser, {"menu_width": 300})

    assert answer.json() == {**USUAL, "theme": "dark", "menu_width": 300}


@pytest.mark.parametrize("width", [280, 520])
def test_menu_may_be_as_wide_as_the_screen_allows(width: int) -> None:
    browser, _ = logged_in(staff())

    assert choose(browser, {"menu_width": width}).json()["menu_width"] == width


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("theme", "neon"),
        ("theme", None),
        ("palette", "#ff0000"),
        ("palette", ""),
        ("text_size", "huge"),
        ("menu_width", 279),
        ("menu_width", 521),
        ("menu_width", "wide"),
        ("menu_collapsed", "maybe"),
        ("background", "https://example.test/x.png"),
        ("user", "00000000-0000-0000-0000-000000000000"),
    ],
)
def test_unknown_field_or_value_changes_nothing(field: str, value: object) -> None:
    browser, _ = logged_in(staff())

    answer = choose(browser, {"text_size": "larger", field: value})

    assert answer.status_code == 400
    assert field in answer.json()["errors"]
    assert browser.get(MINE).json() == USUAL


def test_choice_of_one_person_changes_nothing_for_another() -> None:
    anna, _ = logged_in(staff())
    ewa, _ = logged_in(staff("ewa@example.test"))

    choose(anna, {"theme": "dark"})
    choose(ewa, {"palette": "ocean"})

    assert anna.get(MINE).json() == {**USUAL, "theme": "dark"}
    assert ewa.get(MINE).json() == {**USUAL, "palette": "ocean"}
