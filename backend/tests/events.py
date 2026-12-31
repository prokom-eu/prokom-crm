"""Events for tests of reactions. An app writes to the log only through its actions, so a test
that needs an event of another app, or an event delivered twice, asks here.
"""

from collections.abc import Callable
from uuid import UUID

from core.auth.tests.builders import CLOCK, NOW
from core.domain.clock import Clock
from core.domain.ids import new_id
from core.events.application.deliveries import deliver_due
from core.events.application.log import record_event
from core.events.domain.actor import Actor
from core.events.models import Event, EventDelivery
from core.events.subscribers import subscribers


def happened(name: str, *, case_id: UUID | None = None) -> Event:
    return record_event(
        name,
        actor=Actor.person(new_id()),
        correlation_id=new_id(),
        occurred_at=NOW,
        case_id=case_id,
    )


def deliver_twice(between: Callable[[], object] = lambda: None, *, clock: Clock = CLOCK) -> None:
    """As after a crash between the reaction and the note that it is over."""
    before = [*Event.objects.all()]
    deliver_due(clock)
    between()
    EventDelivery.objects.bulk_create(
        EventDelivery(event=event, subscriber=one.name, next_attempt_at=NOW)
        for event in before
        for one in subscribers.of(event.type)
    )
    deliver_due(clock)
