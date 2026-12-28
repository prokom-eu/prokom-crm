"""A message inside the system: a list and a counter for one person (docs/05 §9)."""

from datetime import datetime, timedelta

import pytest
from pytest_django import DjangoAssertNumQueries

from core.auth.models import StaffUser
from core.auth.tests.browser import Browser, logged_in
from core.auth.tests.builders import NOW, staff
from core.calendar.clock import FixedClock
from core.dataclass.classes import DataClass
from core.domain.ids import ObjectRef, new_id
from core.events.domain.actor import Actor
from core.events.domain.recorded import RecordedEvent
from core.modules.tests.builders import register_examples, turn
from core.notifications.application.inbox import notify
from core.notifications.models import Notification

pytestmark = pytest.mark.django_db
LIST = "/api/v1/notifications"
CASE = ObjectRef("case", new_id())


def event(delivered_to: str = "cases.tell_owner") -> RecordedEvent:
    return RecordedEvent(
        id=new_id(),
        type="case.assigned",
        schema_version=1,
        occurred_at=NOW,
        actor=Actor.automated("example.nightly"),
        correlation_id=new_id(),
        subject=CASE,
        customer_id=None,
        case_id=None,
        payload={},
        data_class=DataClass.INTERNAL,
        delivered_to=delivered_to,
    )


def tell(
    *people: StaffUser,
    text: str = "Masz nową sprawę",
    about: RecordedEvent | None = None,
    module: str = "",
    at: datetime = NOW,
) -> None:
    notify(about or event(), recipients=people, text=text, module=module, clock=FixedClock(at))


def mark_read(browser: Browser, ids: object) -> object:
    token = {"X-CSRFToken": browser.cookies["csrftoken"].value, "Origin": browser.origin}
    return browser.post(f"{LIST}/read", {"ids": ids}, format="json", headers=token)


def test_person_sees_the_newest_first_and_how_many_are_unread() -> None:
    anna = staff()
    browser = logged_in(anna)[0]
    tell(anna, text="starsze")
    tell(anna, text="nowsze", at=NOW + timedelta(minutes=1))

    answer = browser.get(LIST).json()

    assert answer["unread"] == 2
    assert [one["text"] for one in answer["items"]] == ["nowsze", "starsze"]
    newest = Notification.objects.get(text="nowsze")
    assert answer["items"][0] == {
        "id": str(newest.pk),
        "text": "nowsze",
        "subject": {"kind": "case", "id": str(CASE.id)},
        "created_at": "2027-01-14T10:01:00+01:00",
        "is_read": False,
    }


def test_event_delivered_twice_tells_once() -> None:
    anna, once = staff(), event()

    tell(anna, about=once)
    tell(anna, about=once)

    assert Notification.objects.count() == 1


def test_two_reactions_to_one_event_may_both_tell_the_person() -> None:
    anna = staff()

    tell(anna, about=event("cases.tell_owner"))
    tell(anna, about=event("offers.tell_owner"))

    assert Notification.objects.count() == 2


def test_disabled_account_and_repeated_person_get_nothing_more() -> None:
    anna = staff()

    tell(anna, anna, staff("dawny@example.test", is_active=False))

    assert [one.recipient for one in Notification.objects.all()] == [anna]


def test_reading_lowers_the_counter_and_keeps_the_time_of_the_first_look() -> None:
    anna = staff()
    browser = logged_in(anna)[0]
    tell(anna)
    tell(anna)
    one = Notification.objects.order_by("id").first()
    assert one

    assert mark_read(browser, [str(one.pk)]).json() == {"unread": 1}  # type: ignore[attr-defined]  # why: a response of the test client
    one.refresh_from_db()
    first_look = one.read_at
    mark_read(browser, [str(one.pk)])

    one.refresh_from_db()
    assert first_look is not None
    assert one.read_at == first_look


def test_module_that_is_off_is_silent_and_speaks_again_later(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    register_examples(monkeypatch)
    anna = staff()
    browser = logged_in(anna)[0]
    tell(anna, module="customers", text="klient")
    tell(anna, text="rdzeń")

    turn("customers", on=False)
    silent = browser.get(LIST).json()
    turn("customers", on=True, user=anna)
    again = browser.get(LIST).json()

    assert (silent["unread"], [one["text"] for one in silent["items"]]) == (1, ["rdzeń"])
    assert again["unread"] == 2


def test_list_is_short_and_costs_the_same_for_many(
    django_assert_max_num_queries: DjangoAssertNumQueries,
) -> None:
    anna = staff()
    browser = logged_in(anna)[0]
    for _ in range(60):
        tell(anna)

    with django_assert_max_num_queries(5):
        answer = browser.get(LIST).json()

    assert (answer["unread"], len(answer["items"])) == (60, 50)


@pytest.mark.parametrize("ids", [None, [], "all", ["not-an-id"], [str(new_id())] * 101])
def test_malformed_list_of_read_ones_is_refused(ids: object) -> None:
    browser = logged_in(staff())[0]

    assert mark_read(browser, ids).status_code == 400  # type: ignore[attr-defined]  # why: as above
