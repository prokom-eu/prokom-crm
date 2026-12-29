from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from apps.bridge.domain.batches import IncomingRecord


@dataclass(frozen=True, slots=True)
class IncomingBatch:
    # Given by the program; the same for every attempt to deliver this batch.
    number: UUID
    kind: str
    format_version: int
    records: tuple[IncomingRecord, ...]


@dataclass(frozen=True, slots=True)
class ClientState:
    id: UUID
    name: str
    has_token: bool
    last_seen_at: datetime | None
    program_version: str
    # When the last accepted batch of each kind came: since then we have no newer data.
    data_until: Mapping[str, datetime]
