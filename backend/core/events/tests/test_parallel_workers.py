"""Two workers at once, each on its own database connection."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Event as Signal

import pytest
from django.db import connections, transaction

from core.auth.tests.builders import CLOCK, NOW
from core.calendar.clock import FixedClock
from core.domain.clock import Clock
from core.events.application.deliveries import deliver_due
from core.events.domain.recorded import RecordedEvent
from core.events.models import EventDelivery
from core.events.subscribers import Subscriber, subscribers
from core.events.tests.builders import EXAMPLE, an_event

pytestmark = pytest.mark.django_db(transaction=True)
SECONDS = 3


def work(clock: Clock) -> None:
    try:
        deliver_due(clock)
    finally:
        connections.close_all()


def test_reaction_longer_than_the_pause_is_not_started_again(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    started, go_on = Signal(), Signal()
    runs: list[RecordedEvent] = []

    def slow(event: RecordedEvent, _clock: Clock) -> None:
        runs.append(event)
        started.set()
        assert go_on.wait(SECONDS)

    monkeypatch.setattr("celery.current_app.send_task", lambda *_, **__: None)
    monkeypatch.setattr(subscribers, "_subscribers", {})
    subscribers.register(Subscriber("example.slow", {EXAMPLE.name}, slow))
    with transaction.atomic():
        an_event()

    with ThreadPoolExecutor(2) as pool:
        first = pool.submit(work, CLOCK)
        assert started.wait(SECONDS)
        # The second worker comes when the pause is over, and must not wait for the first one.
        pool.submit(work, FixedClock(NOW + timedelta(hours=1))).result(SECONDS)
        go_on.set()
        first.result(SECONDS)

    assert len(runs) == 1
    assert not EventDelivery.objects.exists()
