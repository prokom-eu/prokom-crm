"""What travels to the CRM (docs/08 §2)."""

import json
import re
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol
from uuid import UUID

type Content = Mapping[str, str | int | bool | None]

# Limits of one batch. A server in front of the CRM usually stops a request above 1 MB.
MOST_RECORDS = 200
MOST_BYTES = 900_000
LONGEST_SOURCE_ID = 100
_BROKEN = re.compile(r"[\x00\ud800-\udfff]")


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
    # When its records were read from the source.
    read_at: datetime
    # Ready to send: the same bytes every time, also after an update of the program.
    body: bytes = field(repr=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class Packer:
    """Turns records of one source into batches. `skip` hears about records that cannot travel."""

    source: Source
    # When the source was read. A batch may wait for days, and the CRM must know which copy of
    # a record is the newer one.
    read_at: datetime
    new_id: Callable[[], UUID]
    skip: Callable[[str, str], None]

    def pack(self, records: Iterable[Record]) -> list[Batch]:
        """At least one batch: an empty one says that the source was read and has nothing new."""
        batches: list[Batch] = []
        chosen: list[bytes] = []
        for row in self._rows(records):
            if chosen and sum(map(len, chosen)) + len(chosen) + len(row) > MOST_BYTES:
                batches.append(self._batch(chosen))
                chosen = []
            chosen.append(row)
        return [*batches, self._batch(chosen)]

    def _rows(self, records: Iterable[Record]) -> Iterator[bytes]:
        """One broken record must not hold back the others for ever."""
        for record in records:
            if not 0 < len(record.source_id) <= LONGEST_SOURCE_ID:
                self.skip(repr(record.source_id[:LONGEST_SOURCE_ID]), "wrong_source_id")
                continue
            if _has_broken_text(record):
                self.skip(repr(record.source_id), "broken_text")
                continue
            row = _json({"source_id": record.source_id, "content": record.content})
            if len(row) > MOST_BYTES:
                self.skip(record.source_id, "too_large")
                continue
            yield row

    def _batch(self, rows: list[bytes]) -> Batch:
        batch_id = self.new_id()
        head = _json(
            {
                "id": str(batch_id),
                "kind": self.source.kind,
                "format_version": self.source.format_version,
                "read_at": self.read_at.isoformat(),
            }
        )
        body = head[:-1] + b',"records":[' + b",".join(rows) + b"]}"
        return Batch(batch_id, self.source.kind, len(rows), self.read_at, body)


def _has_broken_text(record: Record) -> bool:
    """`nvarchar` in SQL Server can hold half of a character or a zero one; PostgreSQL cannot."""
    texts = (record.source_id, *record.content, *record.content.values())
    return any(isinstance(text, str) and _BROKEN.search(text) for text in texts)


def _json(value: Mapping[str, object]) -> bytes:
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return text.encode()
