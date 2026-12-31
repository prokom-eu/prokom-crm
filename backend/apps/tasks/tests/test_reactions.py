"""Reminders that come by themselves (KA 2, 3 and 4 of step 1.5)."""

from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

import pytest

from apps.offers.application.events import VERSION_SENT
from apps.offers.application.schedule import watch_validity
from apps.tasks.application.errors import NobodyToRemindError
from apps.tasks.application.rules import CALL_AFTER_OFFER, who_acts_for
from apps.tasks.domain.kinds import Origin
from apps.tasks.models import Promise, Task
from apps.tasks.tests.builders import comment_by
from core.actions.application.context import Context
from core.auth.application.accounts import disable_account
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK, NOW, staff
from core.calendar.clock import FixedClock
from core.domain.ids import new_id
from core.domain.lines import BusinessLine
from core.events.application.deliveries import deliver_due
from core.events.domain.actor import Actor
from core.events.models import Event, EventDelivery
from core.notifications.models import Notification
from core.permissions.roles import Role
from core.settings.application.commands import change_setting
from tests.company import boss, seller
from tests.events import deliver_twice, happened
from tests.offers import ending
from tests.work import closed, led_by, new_case, won

pytestmark = pytest.mark.django_db


def offer_sent(case_id: UUID | None) -> Event:
    return happened(VERSION_SENT.name, case_id=case_id)


def test_sent_offer_adds_one_call_after_two_business_days() -> None:
    anna = seller()
    case = led_by(anna)
    event = offer_sent(case.pk)

    deliver_twice()

    task = Task.objects.get()
    assert (task.title, task.assignee, task.case_id) == ("Zadzwoń w sprawie oferty", anna, case.pk)
    # From Thursday, over the weekend.
    assert task.due_at == datetime.fromisoformat("2027-01-18T17:00:00+01:00")
    assert (task.origin, task.created_by) == (Origin.RULE, None)
    added = Event.objects.get(type="task.added")
    assert (added.correlation_id, added.automation) == (
        event.correlation_id,
        "tasks.call_after_offer",
    )


@pytest.mark.parametrize("happens", [lambda anna: offer_sent(led_by(anna).pk), won])
def test_event_repeated_after_the_leader_left_acts_once(
    happens: Callable[[StaffUser], Any],
) -> None:
    anna = seller()
    happens(anna)

    deliver_twice(between=lambda: disable_account(anna, actor=boss(), clock=CLOCK))

    assert not EventDelivery.objects.exists()
    assert Task.objects.count() + Promise.objects.count() == 1


def test_number_of_days_is_the_one_from_the_day_of_the_event() -> None:
    offer_sent(led_by(seller()).pk)
    later = Context.for_person(
        boss(), clock=FixedClock(NOW + timedelta(minutes=1)), idempotency_key="k"
    )
    change_setting(later, key=CALL_AFTER_OFFER.key, value=9)

    deliver_due(FixedClock(NOW + timedelta(minutes=2)))

    assert Task.objects.get().due_at == datetime.fromisoformat("2027-01-18T17:00:00+01:00")


def test_offer_without_a_case_reminds_nobody() -> None:
    offer_sent(None)

    deliver_due(CLOCK)

    assert not Task.objects.exists()


@pytest.mark.parametrize(("finish", "promises"), [(won, 1), (closed, 0)])
def test_won_case_adds_one_promise_of_a_call(
    finish: Callable[[StaffUser], Any], promises: int
) -> None:
    anna = seller()
    case = finish(anna)

    deliver_twice()

    assert Promise.objects.count() == promises
    for promise in Promise.objects.all():
        assert (promise.promised_by, promise.case_id) == (anna, case.pk)
        assert promise.due_at == datetime.fromisoformat("2027-01-28T17:00:00+01:00")


def test_reminder_goes_to_an_owner_when_the_leader_has_left() -> None:
    anna = seller()
    led, untaken = led_by(anna), new_case()
    disable_account(anna, actor=boss(), clock=CLOCK)
    for case in (led, untaken):
        offer_sent(case.pk)

    deliver_due(CLOCK)

    assert [one.assignee for one in Task.objects.all()] == [boss(), boss()]


def test_reminder_of_a_leader_who_left_goes_to_an_active_owner() -> None:
    first, second = boss(), staff("szefowa@example.test", role=Role.OWNER)
    case = new_case()
    disable_account(min(first, second, key=lambda one: one.pk), actor=second, clock=CLOCK)

    assert who_acts_for(case.pk) == max(first.pk, second.pk)

    StaffUser.objects.update(is_active=False)
    with pytest.raises(NobodyToRemindError):
        who_acts_for(case.pk)


def test_late_reaction_still_reminds() -> None:
    anna = seller()
    offer_sent(led_by(anna).pk)

    deliver_due(FixedClock(NOW + timedelta(days=30)))

    assert Task.objects.get().due_at < NOW + timedelta(days=30)


def test_mention_tells_only_those_who_see_the_case() -> None:
    anna, ola = seller(), seller(email="ola@example.test")
    shop = seller(BusinessLine.SHOPS, email="sklep@example.test")
    without_right = seller(email="lada@example.test", role=Role.SHOP)
    case = led_by(anna)
    named = (ola.pk, shop.pk, without_right.pk, anna.pk, new_id())

    comment_by(anna, case.pk, *named)
    deliver_twice()

    message = Notification.objects.get(source="tasks.tell_mentioned")
    # A comment has no screen of its own.
    assert (message.subject_kind, message.subject_id) == ("case", case.pk)
    assert message.recipient == ola
    assert message.text == f"{anna.full_name} pisze do Ciebie w sprawie {case.number}."


def test_offer_that_is_about_to_end_adds_one_task_for_the_leader_of_the_case() -> None:
    known = ending()
    watch_validity(
        Context(actor=Actor.automated("offers.validity"), granted={"offers.edit"}, clock=CLOCK)
    )

    deliver_twice()

    task = Task.objects.get(title__startswith="Oferta")
    assert task.title == f"Oferta {known.number} jest ważna do 17.01.2027: zapytaj klienta"
    assert (task.assignee, task.case_id, task.origin) == (boss(), known.case_id, Origin.RULE)
    assert task.due_at == datetime.fromisoformat("2027-01-15T17:00:00+01:00")
