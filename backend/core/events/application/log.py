"""The only way into the event log (docs/05 §3)."""

from collections.abc import Collection, Mapping
from datetime import datetime
from uuid import UUID

from django.db import connection

from core.domain.clock import require_zone
from core.domain.errors import DomainError
from core.domain.ids import ObjectRef
from core.events.application.deliveries import plan_deliveries
from core.events.domain.actor import Actor
from core.events.models import Event
from core.events.registry import EventType, event_types

type Fields = Mapping[str, object]


class EventOutsideTransactionError(RuntimeError):
    """The change and its trace could part: one saved, the other lost."""


class UndeclaredFieldsError(DomainError, code="undeclared_event_fields"):
    """Carries `type` and `fields`: names that the definition of the event does not have."""


def record_event(  # noqa: PLR0913 why: one row of the log, every part of it named
    name: str,
    *,
    actor: Actor,
    correlation_id: UUID,
    occurred_at: datetime,
    subject: ObjectRef | None = None,
    customer_id: UUID | None = None,
    case_id: UUID | None = None,
    before: Fields | None = None,
    after: Fields | None = None,
    data: Fields | None = None,
) -> Event:
    """A change tells its fields `before` and `after`; anything else goes to `data`."""
    if not connection.in_atomic_block:
        raise EventOutsideTransactionError(name)
    require_zone(occurred_at)
    event_type = event_types.get(name)
    parts = {"before": before, "after": after, "data": data}
    payload = {part: dict(fields) for part, fields in parts.items() if fields is not None}
    _require_declared(event_type, payload)
    event = Event.objects.create(
        type=event_type.name,
        schema_version=event_type.version,
        occurred_at=occurred_at,
        actor_kind=actor.kind,
        actor_id=actor.id,
        automation=actor.automation,
        on_behalf_of=actor.on_behalf_of,
        correlation_id=correlation_id,
        subject_kind=subject.kind if subject else "",
        subject_id=subject.id if subject else None,
        customer_id=customer_id,
        case_id=case_id,
        payload=payload,
        data_class=event_type.class_with(name for part in payload.values() for name in part),
    )
    plan_deliveries(event, due=occurred_at)
    return event


def all_recorded(events: Collection[UUID]) -> bool:
    """Whether the log still holds each of them; a savepoint may have taken some back."""
    return Event.objects.filter(pk__in=events).count() == len(events)


def _require_declared(event_type: EventType, payload: Mapping[str, Fields]) -> None:
    # why: the log cannot be cleaned, so a field gets in only when somebody has listed it.
    undeclared = {
        name
        for part in payload.values()
        for name, value in part.items()
        if name not in event_type.fields or _hides_fields(value)
    }
    if undeclared:
        raise UndeclaredFieldsError(type=event_type.name, fields=sorted(undeclared))


def _hides_fields(value: object) -> bool:
    if isinstance(value, list | tuple | set | frozenset):
        return any(_hides_fields(item) for item in value)
    return isinstance(value, Mapping)
