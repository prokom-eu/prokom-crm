"""Memory of the program: what waits to be sent and how far each source has been read.

A batch and the new position of its source are saved together. If the computer loses power, the
program neither skips a record nor sends one that the CRM has not been promised.
"""

import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from uuid import UUID

from prokom_agent.batches import Batch

_SCHEMA = """
CREATE TABLE IF NOT EXISTS batch (
    position INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL,
    size INTEGER NOT NULL,
    read_at TEXT NOT NULL,
    body BLOB NOT NULL,
    refused_with TEXT,
    refused_at TEXT
);
CREATE TABLE IF NOT EXISTS source (
    kind TEXT PRIMARY KEY,
    cursor TEXT NOT NULL,
    read_at TEXT
);
"""


@dataclass(frozen=True, slots=True)
class Position:
    cursor: str
    # When the source was last read to the end; None while a long reading is still going on.
    read_at: datetime | None


class AlreadyRunningError(Exception):
    """A second copy would read the same records and send them under other identifiers."""


@contextmanager
def only_copy(folder: Path) -> Iterator[None]:
    """Held as long as the program works. The system frees it also when the program is killed."""
    with closing(sqlite3.connect(folder / "lock.sqlite3", timeout=0)) as lock:
        try:
            lock.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError:
            raise AlreadyRunningError from None
        yield


class Outbox:
    def __init__(self, path: Path) -> None:
        self._path = path
        with closing(self._open()) as connection:
            connection.executescript(_SCHEMA)

    def _open(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._path)
        # why: customers' data must not stay in free pages of the file after it has been sent.
        connection.execute("PRAGMA secure_delete = ON")
        return connection

    def position(self, kind: str) -> Position | None:
        with closing(self._open()) as connection:
            row = connection.execute(
                "SELECT cursor, read_at FROM source WHERE kind = ?", (kind,)
            ).fetchone()
        if row is None:
            return None
        return Position(row[0], datetime.fromisoformat(row[1]) if row[1] else None)

    def add(self, kind: str, batches: Sequence[Batch], position: Position) -> None:
        read_at = position.read_at.isoformat() if position.read_at else None
        with closing(self._open()) as connection, connection:
            connection.executemany(
                "INSERT INTO batch (id, kind, size, read_at, body) VALUES (?, ?, ?, ?, ?)",
                [
                    (str(one.id), one.kind, one.size, one.read_at.isoformat(), one.body)
                    for one in batches
                ],
            )
            connection.execute(
                "INSERT INTO source (kind, cursor, read_at) VALUES (?, ?, ?) "
                "ON CONFLICT (kind) DO UPDATE SET cursor = excluded.cursor, "
                "read_at = excluded.read_at",
                (kind, position.cursor, read_at),
            )

    def next_waiting(self) -> Batch | None:
        with closing(self._open()) as connection:
            row = connection.execute(
                "SELECT id, kind, size, read_at, body FROM batch WHERE refused_with IS NULL "
                "ORDER BY position LIMIT 1"
            ).fetchone()
        if row is None:
            return None
        return Batch(UUID(row[0]), row[1], row[2], datetime.fromisoformat(row[3]), row[4])

    def forget(self, batch: Batch) -> None:
        """The CRM has it, so the company computer no longer needs a copy."""
        self._change("DELETE FROM batch WHERE id = ?", str(batch.id))

    def set_aside(self, batch: Batch, *, reason: str, at: datetime) -> None:
        """The CRM will never accept it as it is; the next batches must not wait for it."""
        self._change(
            "UPDATE batch SET refused_with = ?, refused_at = ? WHERE id = ?",
            reason,
            at.isoformat(),
            str(batch.id),
        )

    def drop_refused(self, *, before: datetime) -> int:
        """Their sources will be read from the beginning, or these records would be lost for good.

        `before` in the same time zone as `at` above: UTC.
        """
        moment = (before.isoformat(),)
        with closing(self._open()) as connection, connection:
            connection.execute(
                "DELETE FROM source WHERE kind IN (SELECT kind FROM batch WHERE refused_at < ?)",
                moment,
            )
            return connection.execute("DELETE FROM batch WHERE refused_at < ?", moment).rowcount

    def put_back(self) -> int:
        """After an update of the CRM or of the program. Batches return to their old places."""
        return self._change(
            "UPDATE batch SET refused_with = NULL, refused_at = NULL WHERE refused_with IS NOT NULL"
        )

    def counts(self) -> tuple[int, int]:
        """How many batches wait and how many have been set aside."""
        with closing(self._open()) as connection:
            waiting, refused = connection.execute(
                "SELECT COUNT(*) - COUNT(refused_with), COUNT(refused_with) FROM batch"
            ).fetchone()
        return waiting, refused

    def _change(self, statement: str, *values: str) -> int:
        with closing(self._open()) as connection, connection:
            return connection.execute(statement, values).rowcount
