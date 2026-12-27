from datetime import timedelta

import pytest
from django.conf import settings

from config.celery import app
from core.events.application.deliveries import ROUND
from core.events.models import EventDelivery
from core.events.subscribers import Subscriber, subscribers
from core.events.tasks import deliver_events
from core.events.tests.builders import EXAMPLE, an_event


@pytest.mark.django_db
def test_task_delivers_what_waits(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(subscribers, "_subscribers", {})
    subscribers.register(Subscriber("example.inbox", {EXAMPLE.name}, lambda *_: None))
    an_event()
    # why: the event of the test comes from the future, and the task looks at the real clock.
    EventDelivery.objects.update(next_attempt_at="2026-01-01T00:00:00Z")

    deliver_events()

    assert not EventDelivery.objects.exists()


def test_round_ends_before_the_schedule_starts_the_next_one() -> None:
    assert timedelta(minutes=1) > ROUND
    assert settings.CELERY_BEAT_SCHEDULE["deliver-events"]["schedule"] == timedelta(minutes=1)


def test_reaction_that_hangs_is_stopped() -> None:
    assert (deliver_events.soft_time_limit, deliver_events.time_limit) == (600, 660)


def test_every_task_of_the_schedule_exists() -> None:
    """A mistyped name would only show as an error in the log of the worker, every minute."""
    app.loader.import_default_modules()
    planned = {entry["task"] for entry in settings.CELERY_BEAT_SCHEDULE.values()}

    assert planned <= app.tasks.keys()
