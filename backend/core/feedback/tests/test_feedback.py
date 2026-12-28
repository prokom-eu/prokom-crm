"""The button "Uwaga" on every screen (docs/05 §9)."""

from collections.abc import Iterator
from typing import Any

import pytest
import time_machine

from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.auth.tests.browser import Browser, logged_in
from core.auth.tests.builders import CLOCK, NOW, staff
from core.domain.ids import new_id
from core.events.models import Event
from core.feedback.application import commands
from core.feedback.application.commands import InvalidFeedbackError
from core.feedback.models import Feedback
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def frozen_time() -> Iterator[None]:
    with time_machine.travel(NOW, tick=False):
        yield


def send(browser: Browser, *, key: str = "", **body: str) -> Any:
    headers = {
        "X-CSRFToken": browser.cookies["csrftoken"].value,
        "Origin": browser.origin,
        "Idempotency-Key": key or str(new_id()),
    }
    data = {"screen": "/klienci", "text": "Za małe litery"} | body
    return browser.post("/api/v1/feedback", data, format="json", headers=headers)


@pytest.fixture
def anna() -> StaffUser:
    return staff()


@pytest.mark.parametrize("role", list(Role))
def test_everybody_who_works_here_may_send_one(role: Role) -> None:
    person = staff(role=role)

    answer = send(
        logged_in(person)[0], screen="/klienci/01a2-b3", text="  Za małe litery\nw tabeli "
    )

    assert answer.status_code == 201
    saved = Feedback.objects.get(pk=answer.json()["id"])
    assert (saved.screen, saved.text) == ("/klienci/01a2-b3", "Za małe litery\nw tabeli")
    assert (saved.author, saved.created_at) == (person, NOW)


def test_second_click_sends_nothing_more(anna: StaffUser) -> None:
    browser = logged_in(anna)[0]

    first, second = send(browser, key="click"), send(browser, key="click")

    assert first.json() == second.json()
    assert Feedback.objects.count() == 1


def test_log_knows_that_somebody_wrote_but_not_what(anna: StaffUser) -> None:
    answer = send(logged_in(anna)[0], text="Klient Jan Testowy czeka")

    event = Event.objects.get(type="feedback.sent")
    assert str(event.subject_id) == answer.json()["id"]
    assert "Testowy" not in str(event.payload)


@pytest.mark.parametrize(
    "wrong",
    [
        {"text": ""},
        {"text": "   "},
        {"text": "a" * 2001},
        {"screen": ""},
        {"screen": "klienci"},
        # whatever somebody typed into a field of search stays out of the database
        {"screen": "/klienci?szukaj=Jan+Testowy"},
        {"screen": "/klienci#jan"},
        {"screen": "//example.test/klienci"},
        {"screen": "https://example.test/klienci"},
        {"screen": "/" + "a" * 200},
        {"author": "somebody else"},
    ],
)
def test_wrong_input_is_refused(anna: StaffUser, wrong: dict[str, str]) -> None:
    assert send(logged_in(anna)[0], **wrong).status_code == 400
    assert not Feedback.objects.exists()


@pytest.mark.parametrize(
    ("screen", "text"), [("/klienci?szukaj=Jan", "x"), ("/klienci", " "), ("/klienci", "a" * 2001)]
)
def test_other_callers_follow_the_same_rules(anna: StaffUser, screen: str, text: str) -> None:
    ctx = Context.for_person(anna, clock=CLOCK, idempotency_key="k1")

    with pytest.raises(InvalidFeedbackError):
        commands.send_feedback(ctx, screen=screen, text=text)


def test_number_in_an_hour_is_limited(anna: StaffUser, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(commands, "MOST_IN_AN_HOUR", 1)
    browser = logged_in(anna)[0]
    assert send(browser, key="click").status_code == 201

    refused = send(browser)

    assert (refused.status_code, refused.json()["code"]) == (429, "too_much_feedback")
    assert refused.headers["Retry-After"] == "3600"
    # The repeated click still gets its answer.
    assert send(browser, key="click").status_code == 201
    assert send(logged_in(staff("piotr@example.test"))[0]).status_code == 201
