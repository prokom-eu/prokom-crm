"""Reading the log for the timeline of a customer (docs/05 §3)."""

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from core.auth.models import StaffUser
from core.dataclass.classes import DataClass
from core.events.domain.actor import ActorKind
from core.events.models import Event

_FOR_EVERYBODY_IN_THE_TEAM = (DataClass.PUBLIC.value, DataClass.INTERNAL.value)


@dataclass(frozen=True, slots=True, kw_only=True)
class TimelineEntry:
    id: UUID
    type: str
    occurred_at: datetime
    # Empty for a program.
    actor_name: str
    # An agent works in the name of a person, and it has to be seen.
    actor_kind: ActorKind
    subject_kind: str
    subject_id: UUID | None
    details: Mapping[str, object]


def events_of_customers(
    customer_ids: Collection[UUID],
    *,
    types: Collection[str],
    before: UUID | None = None,
    limit: int,
) -> list[TimelineEntry]:
    """The newest first. The caller has already checked the right to these customers.

    `types` is a list and not a filter to skip, because an event of another app may speak of a
    record that this person must not see.
    """
    events = Event.objects.filter(
        customer_id__in=customer_ids, type__in=types, data_class__in=_FOR_EVERYBODY_IN_THE_TEAM
    )
    if before:
        events = events.filter(pk__lt=before)
    found = list(events.order_by("-id")[:limit])
    people = {person for event in found if (person := _person_of(event))}
    names = _names_of(people)
    return [
        TimelineEntry(
            id=event.pk,
            type=event.type,
            occurred_at=event.occurred_at,
            actor_name=names.get(_person_of(event), ""),
            actor_kind=ActorKind(event.actor_kind),
            subject_kind=event.subject_kind,
            subject_id=event.subject_id,
            details=event.payload,
        )
        for event in found
    ]


def _person_of(event: Event) -> UUID | None:
    """For an agent, the person it worked for."""
    return event.on_behalf_of or event.actor_id


def _names_of(people: Collection[UUID]) -> dict[UUID | None, str]:
    return dict(StaffUser.objects.filter(pk__in=people).values_list("pk", "full_name"))
