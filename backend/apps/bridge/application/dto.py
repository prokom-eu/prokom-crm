from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from apps.bridge.domain.batches import IncomingRecord


@dataclass(frozen=True, slots=True, kw_only=True)
class SentBatch:
    """As it came. Nobody has looked yet whether the rows are what they should be."""

    number: UUID
    kind: str
    format_version: int
    read_at: datetime
    rows: Sequence[Mapping[str, object]] = field(repr=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class BatchLabel:
    # Given by the program; the same for every attempt to deliver this batch.
    number: UUID
    kind: str
    format_version: int
    # When the program read the source, by its own clock. The batch may have waited for days.
    read_at: datetime
    # Of everything that came, so a number used for other data is noticed.
    digest: str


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
