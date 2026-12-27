"""Events for tests."""

from core.auth.tests.builders import NOW
from core.domain.ids import ObjectRef, new_id
from core.events.application.log import record_event
from core.events.domain.actor import Actor
from core.events.models import Event
from core.events.registry import EventType, event_types

EXAMPLE = EventType("example.thing.changed", version=1, fields=frozenset({"name", "price"}))


def an_event() -> Event:
    event_types.register(EXAMPLE)
    return record_event(
        EXAMPLE.name,
        actor=Actor.person(new_id()),
        correlation_id=new_id(),
        occurred_at=NOW,
        subject=ObjectRef("thing", new_id()),
        after={"name": "nowa"},
    )
