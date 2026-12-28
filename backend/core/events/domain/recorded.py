"""An event as its subscribers see it: plain data, without the table of the log."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from core.dataclass.classes import DataClass
from core.domain.ids import ObjectRef
from core.events.domain.actor import Actor


@dataclass(frozen=True, slots=True, kw_only=True)
class RecordedEvent:
    id: UUID
    type: str
    schema_version: int
    occurred_at: datetime
    actor: Actor
    # A reaction keeps it, so the whole chain can be found (docs/05 §3).
    correlation_id: UUID
    subject: ObjectRef | None
    customer_id: UUID | None
    case_id: UUID | None
    payload: Mapping[str, Mapping[str, object]]
    # Of the payload. It has to be allowed before any part of the payload goes further.
    data_class: DataClass
    # Name of the subscriber; whatever it does, it does under this name.
    delivered_to: str
