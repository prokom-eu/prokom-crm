from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from apps.bridge.domain.batches import IncomingRecord


@dataclass(frozen=True, slots=True)
class BatchLabel:
    # Given by the program; the same for every attempt to deliver this batch.
    number: UUID
    kind: str
    format_version: int
    # When the program read the source, by its own clock. The batch may have waited for days.
    read_at: datetime


@dataclass(frozen=True, slots=True)
class IncomingBatch:
    label: BatchLabel
    records: tuple[IncomingRecord, ...]


@dataclass(frozen=True, slots=True)
class ClientState:
    id: UUID
    name: str
    has_token: bool
    last_seen_at: datetime | None
    program_version: str
    # When the source of each kind was last read: since then we have no newer data.
    data_until: Mapping[str, datetime]
