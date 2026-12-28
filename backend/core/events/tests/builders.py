"""Events for tests."""

from uuid import UUID

from core.auth.tests.builders import NOW
from core.dataclass.classes import DataClass
from core.domain.ids import ObjectRef, new_id
from core.events.application.log import record_event
from core.events.domain.actor import Actor
from core.events.models import Event
from core.events.registry import EventType, event_types

EXAMPLE = EventType(
    "example.thing.changed",
    version=1,
    fields={"name": DataClass.INTERNAL, "price": DataClass.INTERNAL},
    data_class=DataClass.INTERNAL,
)


def an_event(
    *,
    actor: Actor | None = None,
    customer_id: UUID | None = None,
    case_id: UUID | None = None,
) -> Event:
    event_types.register(EXAMPLE)
    return record_event(
        EXAMPLE.name,
        actor=actor or Actor.person(new_id()),
        correlation_id=new_id(),
        occurred_at=NOW,
        subject=ObjectRef("thing", new_id()),
        customer_id=customer_id,
        case_id=case_id,
        after={"name": "nowa"},
    )
