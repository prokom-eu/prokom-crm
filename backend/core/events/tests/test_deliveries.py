"""KA4: a reaction may fail without harm to the change, and it is tried again (docs/03 §5)."""

import socket
from collections.abc import Callable, Iterator
from datetime import datetime, timedelta

import pytest
from django.db import connection, transaction
from kombu import Connection
from kombu.exceptions import OperationalError
from pytest_django import DjangoCaptureOnCommitCallbacks
from structlog.testing import capture_logs

from core.auth.tests.builders import NOW
from core.calendar.clock import FixedClock
from core.domain.clock import Clock
from core.domain.ids import new_id
from core.events.application import deliveries
from core.events.application.deliveries import DELIVER_TASK, deliver_due
from core.events.domain.actor import Actor
from core.events.domain.recorded import RecordedEvent
from core.events.models import Event, EventDelivery
from core.events.subscribers import Reaction, Subscriber, subscriber, subscribers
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


@pytest.mark.parametrize(
    "actor",
    [
        Actor.person(new_id()),
        Actor.agent(new_id(), on_behalf_of=new_id()),
        Actor.automated("example.nightly"),
    ],
    ids=lambda actor: actor.kind,
)
def test_subscriber_learns_who_acted_and_for_which_customer(
    subscribe: Subscribe, actor: Actor
) -> None:
    inbox = Inbox()
    subscribe("example.inbox", inbox)
    customer, case = new_id(), new_id()
    an_event(actor=actor, customer_id=customer, case_id=case)

    deliver_due(after(seconds=0))

    [received] = inbox.received
    assert received.actor == actor
    assert (received.customer_id, received.case_id) == (customer, case)
    assert received.delivered_to == "example.inbox"


class PassingClock:
    """Every look at it is 20 seconds later."""

    def __init__(self) -> None:
        self._looks = 0

    def now(self) -> datetime:
        self._looks += 1
        return NOW + timedelta(seconds=20 * self._looks)


def test_slow_reactions_do_not_hold_the_worker_for_ever(subscribe: Subscribe) -> None:
    inbox = Inbox()
    subscribe("example.inbox", inbox)
    for _ in range(10):
        an_event()

    deliver_due(PassingClock())

    assert 0 < len(inbox.received) < 10
    assert EventDelivery.objects.filter(attempts=0).count() == 10 - len(inbox.received)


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


def test_reaction_declared_by_an_app_gets_the_event(subscribe: Subscribe) -> None:  # noqa: ARG001 why: it empties the registry
    received: list[RecordedEvent] = []

    @subscriber("example.declared", events={EXAMPLE.name})
    def react(event: RecordedEvent, _clock: Clock) -> None:
        received.append(event)

    event = an_event()
    deliver_due(after(seconds=0))

    assert [one.id for one in received] == [event.pk]
    assert callable(react)


def test_delivery_finished_by_another_worker_is_left_alone(
    subscribe: Subscribe, monkeypatch: pytest.MonkeyPatch
) -> None:
    inbox = Inbox()
    subscribe("example.inbox", inbox)
    an_event()
    claim = deliveries._claim

    def claim_too_late(clock: Clock) -> EventDelivery | None:
        claimed = claim(clock)
        EventDelivery.objects.all().delete()
        return claimed

    monkeypatch.setattr(deliveries, "_claim", claim_too_late)
    deliver_due(after(seconds=0))

    assert inbox.received == []


def test_failure_is_logged_with_its_place_and_without_its_text(subscribe: Subscribe) -> None:
    customer = "Jan Testowy, 600 000 000"

    def leak(_event: RecordedEvent, _clock: Clock) -> None:
        raise LookupError(customer)

    subscribe("example.leak", leak)
    event = an_event()

    with capture_logs() as logs:
        deliver_due(after(seconds=0))

    [entry] = logs
    assert (entry["event"], entry["error"]) == ("event_delivery_failed", "LookupError")
    assert (entry["event_id"], entry["attempts"]) == (str(event.pk), 1)
    assert entry["place"].startswith("test_deliveries.py:")
    assert entry["will_be_repeated"] is True
    assert "Testowy" not in str(entry)


@pytest.mark.django_db(transaction=True)
def test_failure_after_the_reaction_is_saved_says_it_will_not_be_repeated(
    subscribe: Subscribe, monkeypatch: pytest.MonkeyPatch
) -> None:
    def later() -> None:
        raise LookupError

    monkeypatch.setattr("celery.current_app.send_task", lambda *_, **__: None)
    subscribe("example.later", lambda *_: transaction.on_commit(later))
    with transaction.atomic():
        an_event()

    with capture_logs() as logs:
        deliver_due(after(seconds=0))

    assert [entry["will_be_repeated"] for entry in logs] == [False]
    assert not EventDelivery.objects.exists()


@pytest.fixture
def silent_queue() -> Iterator[str]:
    """Accepts a connection and never answers."""
    with socket.create_server(("127.0.0.1", 0)) as server:
        yield f"redis://127.0.0.1:{server.getsockname()[1]}/0"


def test_silent_queue_does_not_keep_the_person_waiting(
    subscribe: Subscribe,
    silent_queue: str,
    monkeypatch: pytest.MonkeyPatch,
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    monkeypatch.setattr("celery.current_app.connection_for_write", lambda: Connection(silent_queue))
    subscribe("example.inbox", Inbox())

    # why: shorter than for people, because the test is about having a limit at all.
    monkeypatch.setitem(deliveries._IMPATIENT, "socket_timeout", 0.1)

    with django_capture_on_commit_callbacks(execute=True):
        an_event()

    assert (Event.objects.count(), EventDelivery.objects.count()) == (1, 1)


def test_dead_queue_does_not_spoil_the_change(
    subscribe: Subscribe,
    monkeypatch: pytest.MonkeyPatch,
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    asked: list[tuple[str, set[str]]] = []

    def refuse(name: str, **options: object) -> None:
        asked.append((name, set(options)))
        raise OperationalError

    monkeypatch.setattr("celery.current_app.send_task", refuse)
    subscribe("example.inbox", Inbox())

    with django_capture_on_commit_callbacks(execute=True):
        # why: other work planned earlier in the change must not pass for the request.
        transaction.on_commit(lambda: None)
        with transaction.atomic():
            an_event()
            transaction.set_rollback(True)
        an_event()
        an_event()

    # One request for the whole change, and no data of the event in the queue.
    assert asked == [(DELIVER_TASK, {"connection", "retry", "expires"})]
    assert (Event.objects.count(), EventDelivery.objects.count()) == (2, 2)
