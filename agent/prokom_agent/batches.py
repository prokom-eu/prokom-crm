"""What travels to the CRM (docs/08 §2)."""

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Protocol
from uuid import UUID

type Content = Mapping[str, str | int | bool | None]

# Records in one batch; with room to spare below the size that the CRM accepts.
LARGEST_BATCH = 200


@dataclass(frozen=True, slots=True)
class Record:
    """One row of the source. `content` may hold personal data, so it never shows in `repr`."""

    source_id: str
    content: Content = field(repr=False)


@dataclass(frozen=True, slots=True)
class Page:
    """`cursor` says how far the source has been read; only the source knows what it means."""

    records: tuple[Record, ...]
    cursor: str
    is_last: bool


class Source(Protocol):
    """A system in the company. Reading must never change anything in it."""

    # Kind of data, e.g. "customers", and the version of its format.
    kind: str
    format_version: int

    def read(self, after: str | None, limit: int) -> Page:
        """Records added or changed after the cursor, oldest first."""
        ...


@dataclass(frozen=True, slots=True)
class Batch:
    id: UUID
    kind: str
    size: int
    # Ready to send: the same bytes every time, also after an update of the program.
    body: bytes = field(repr=False)


def pack(batch_id: UUID, source: Source, records: Iterable[Record]) -> Batch:
    """An empty batch is fine: it says that the source was read and has nothing new."""
    listed = [{"source_id": record.source_id, "content": record.content} for record in records]
    body = json.dumps(
        {
            "id": str(batch_id),
            "kind": source.kind,
            "format_version": source.format_version,
            "records": listed,
        },
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )
    return Batch(batch_id, source.kind, len(listed), body.encode())
