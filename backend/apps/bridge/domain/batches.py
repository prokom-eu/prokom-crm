"""What a batch from the company may look like (docs/08 §2)."""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from core.domain.errors import DomainError

# Kinds of data and the only version of their format that we can read. A new version of the
# program may know more than the server, so an unknown one is refused, never guessed.
FORMATS: Mapping[str, int] = {"customers": 1}

MOST_RECORDS = 500
LONGEST_SOURCE_ID = 100
KIND = re.compile(r"[a-z][a-z_]{0,39}")


class UnknownBatchFormatError(DomainError, code="unknown_batch_format"):
    """Carries `kind`, `format_version` and `known_version` (None for an unknown kind)."""


class InvalidBatchError(DomainError, code="invalid_batch"):
    """Too long, one record twice (the later one would hide the other) or a value we cannot keep."""


@dataclass(frozen=True, slots=True)
class IncomingRecord:
    source_id: str
    # Numbers with a fraction come as text, because a float would lose a grosz.
    content: Mapping[str, object] = field(repr=False)


def read_records(
    kind: str, format_version: int, rows: Sequence[Mapping[str, object]]
) -> tuple[IncomingRecord, ...]:
    """All of them or none: a batch without some of its records would look complete."""
    known = FORMATS.get(kind)
    if known != format_version:
        raise UnknownBatchFormatError(kind=kind, format_version=format_version, known_version=known)
    records = tuple(_read(row) for row in rows)
    names = {record.source_id for record in records if record}
    if len(rows) > MOST_RECORDS or len(names) != len(rows):
        raise InvalidBatchError(kind=kind)
    return tuple(filter(None, records))


def _read(row: Mapping[str, object]) -> IncomingRecord | None:
    match dict(row):
        case {"source_id": str(name), "content": dict(content), **rest} if not rest:
            is_named = 0 < len(name) <= LONGEST_SOURCE_ID and _can_be_kept(name)
            return IncomingRecord(name, content) if is_named and _is_flat(content) else None
        case _:
            return None


def _is_flat(content: Mapping[str, object]) -> bool:
    return all(_can_be_kept(text) for item in content.items() for text in item)


def _can_be_kept(value: object) -> bool:
    if isinstance(value, str):
        # why: PostgreSQL keeps no such character, and the whole batch would fail every time.
        return "\x00" not in value
    return value is None or isinstance(value, int)
