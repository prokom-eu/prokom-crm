"""KA4: a reaction may fail without harm to the change, and it is tried again (docs/03 §5)."""

from collections.abc import Callable
from datetime import timedelta

import pytest
from django.db import connection, transaction
from kombu.exceptions import OperationalError
from pytest_django import DjangoCaptureOnCommitCallbacks

from core.auth.tests.builders import NOW
from core.calendar.clock import FixedClock
from core.domain.clock import Clock
from core.events.application.deliveries import DELIVER_TASK, deliver_due
from core.events.domain.recorded import RecordedEvent
from core.events.models import Event, EventDelivery
from core.events.subscribers import Reaction, Subscriber, subscribers
from core.events.tests.builders import EXAMPLE, an_event

pytestmark = pytest.mark.django_db

type Subscribe = Callable[[str, Reaction], None]


def after(**pause: int) -> FixedClock:
    return FixedClock(NOW + timedelta(**pause))


@pytest.fixture
def subscribe(monkeypatch: pytest.MonkeyPatch) -> Subscribe:
    monkeypatch.setattr(subscribers, "_subscribers", {})

    def add(name: str, react: Reaction) -> None:
        subscribers.register(Subscriber(name, {EXAMPLE.name}, react))

    return add


class Inbox:
    """Remembers what it got and fails as many times as it is told to."""

    def __init__(self, *, failures: int = 0) -> None:
        self.failures = failures
        self.received: list[RecordedEvent] = []

    def __call__(self, event: RecordedEvent, clock: Clock) -> None:  # noqa: ARG002 why: the port
        self.received.append(event)
        if len(self.received) <= self.failures:
            raise LookupError


def test_subscriber_gets_the_whole_event_once(subscribe: Subscribe) -> None:
    inbox = Inbox()
    subscribe("example.inbox", inbox)
    event = an_event()

    deliver_due(after(seconds=0))
    deliver_due(after(days=1))

    [received] = inbox.received
    assert (received.id, received.type, received.payload) == (event.pk, event.type, event.payload)
    assert (received.actor.id, received.correlation_id) == (event.actor_id, event.correlation_id)
    assert received.subject
    assert received.subject.id == event.subject_id
    assert not EventDelivery.objects.exists()


def test_failed_delivery_comes_again_and_the_event_stays(subscribe: Subscribe) -> None:
    inbox = Inbox(failures=1)
    subscribe("example.inbox", inbox)
    an_event()

    deliver_due(after(seconds=0))
    assert (len(inbox.received), Event.objects.count()) == (1, 1)
    deliver_due(after(seconds=59))
    assert len(inbox.received) == 1
    deliver_due(after(minutes=1))

    assert inbox.received[0] == inbox.received[1]
    assert not EventDelivery.objects.exists()


def test_failure_of_one_subscriber_does_not_touch_the_others(subscribe: Subscribe) -> None:
    broken, working = Inbox(failures=99), Inbox()
    subscribe("example.broken", broken)
    subscribe("example.working", working)
    an_event()
    an_event()

    deliver_due(after(seconds=0))

    assert len(working.received) == 2
    assert set(EventDelivery.objects.values_list("subscriber", "attempts")) == {
        ("example.broken", 1)
    }


def test_failed_reaction_leaves_nothing_behind(subscribe: Subscribe) -> None:
    def half_done(_event: RecordedEvent, _clock: Clock) -> None:
        an_event()
        raise LookupError

    subscribe("example.half", half_done)
    an_event()

    deliver_due(after(seconds=0))

    assert Event.objects.count() == 1


def test_failure_in_the_database_does_not_stop_the_others(subscribe: Subscribe) -> None:
    def broken_query(_event: RecordedEvent, _clock: Clock) -> None:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1 / 0")

    working = Inbox()
    subscribe("example.broken", broken_query)
    subscribe("example.working", working)
    an_event()

    deliver_due(after(seconds=0))

    assert len(working.received) == 1


def test_attempt_is_counted_before_it_can_kill_the_worker(subscribe: Subscribe) -> None:
    def crash(_event: RecordedEvent, _clock: Clock) -> None:
        raise SystemExit

    subscribe("example.crash", crash)
    an_event()

    with pytest.raises(SystemExit):
        deliver_due(after(seconds=0))

    waiting = EventDelivery.objects.get()
    assert (waiting.attempts, waiting.next_attempt_at) == (1, NOW + timedelta(minutes=1))


def test_change_that_was_undone_is_not_delivered(subscribe: Subscribe) -> None:
    subscribe("example.inbox", Inbox())

    with transaction.atomic():
        an_event()
        transaction.set_rollback(True)

    assert not EventDelivery.objects.exists()


def test_new_subscriber_starts_from_now(subscribe: Subscribe) -> None:
    an_event()
    inbox = Inbox()
    subscribe("example.late", inbox)

    deliver_due(after(days=1))

    assert inbox.received == []


def test_delivery_waits_for_code_that_is_not_there_yet(
    subscribe: Subscribe, monkeypatch: pytest.MonkeyPatch
) -> None:
    inbox = Inbox()
    subscribe("example.inbox", inbox)
    an_event()
    with monkeypatch.context() as old_code:
        old_code.setattr(subscribers, "_subscribers", {})
        deliver_due(after(seconds=0))

    deliver_due(after(minutes=1))

    assert len(inbox.received) == 1


def test_dead_queue_does_not_spoil_the_change(
    subscribe: Subscribe,
    monkeypatch: pytest.MonkeyPatch,
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    asked: list[str] = []

    def refuse(name: str, **_options: object) -> None:
        asked.append(name)
        raise OperationalError

    monkeypatch.setattr("celery.current_app.send_task", refuse)
    subscribe("example.inbox", Inbox())

    with django_capture_on_commit_callbacks(execute=True):
        an_event()

    assert asked == [DELIVER_TASK]
    assert (Event.objects.count(), EventDelivery.objects.count()) == (1, 1)
