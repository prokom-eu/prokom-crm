"""An event leads to an action of an automation (docs/03 §5)."""

from datetime import timedelta

import pytest

from core.actions.application.context import Context
from core.actions.tests.example import ADDED, RIGHT, add_code, codes, context
from core.auth.tests.builders import CLOCK, NOW, staff
from core.calendar.clock import FixedClock
from core.domain.clock import Clock
from core.events.application.deliveries import deliver_due
from core.events.domain.recorded import RecordedEvent
from core.events.models import Event, EventDelivery
from core.events.subscribers import Subscriber, subscribers

pytestmark = pytest.mark.django_db


def follow(event: RecordedEvent, clock: Clock) -> None:
    if event.payload["after"]["name"] == "a":
        ctx = Context.for_reaction(event, granted={RIGHT}, clock=clock)
        add_code(ctx, name="reaction")


def test_reaction_acts_as_an_automation_under_the_number_of_the_event(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(subscribers, "_subscribers", {})
    subscribers.register(Subscriber("example.follow", {ADDED.name}, follow))

    add_code(context(), name="a")
    deliver_due(CLOCK)

    first, second = Event.objects.order_by("id")
    assert codes() == ["a", "reaction"]
    assert (second.actor_kind, second.automation) == ("automation", "example.follow")
    assert second.correlation_id == first.correlation_id


def test_event_delivered_twice_makes_one_change(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(subscribers, "_subscribers", {})
    subscribers.register(Subscriber("example.follow", {ADDED.name}, follow))
    add_code(context(), name="a")
    event = Event.objects.get()
    deliver_due(CLOCK)

    EventDelivery.objects.create(event=event, subscriber="example.follow", next_attempt_at=NOW)
    deliver_due(FixedClock(NOW + timedelta(hours=1)))

    assert codes() == ["a", "reaction"]
    assert not EventDelivery.objects.exists()


def test_two_subscribers_that_call_the_same_action_both_act(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(subscribers, "_subscribers", {})
    subscribers.register(Subscriber("example.follow", {ADDED.name}, follow))
    subscribers.register(Subscriber("example.repeat", {ADDED.name}, follow))
    add_code(context(), name="a")

    deliver_due(CLOCK)

    assert codes() == ["a", "reaction", "reaction"]


def test_every_event_gets_its_own_reaction(monkeypatch: pytest.MonkeyPatch) -> None:
    """With one key for all events the second change would disappear without a word."""
    monkeypatch.setattr(subscribers, "_subscribers", {})
    subscribers.register(Subscriber("example.follow", {ADDED.name}, follow))
    user = staff()
    add_code(context(user, key="k1"), name="a")
    add_code(context(user, key="k2"), name="a")

    deliver_due(CLOCK)

    assert codes() == ["a", "a", "reaction", "reaction"]
