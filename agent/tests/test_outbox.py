import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid7

import pytest

from prokom_agent.batches import Batch
from prokom_agent.outbox import AlreadyRunningError, Outbox, Position, only_copy

READ_AT = datetime(2027, 1, 4, 8, tzinfo=UTC)
CONTENT = "Hotel Halny (przykład)"


def test_memory_survives_a_restart(tmp_path: Path) -> None:
    path = tmp_path / "agent.sqlite3"
    batch = Batch(uuid7(), "customers", 1, READ_AT, b"{}")
    Outbox(path).add("customers", [batch], Position("7", None))

    after_restart = Outbox(path)

    assert after_restart.next_waiting() == batch
    assert after_restart.position("customers") == Position("7", None)


def test_sent_batch_leaves_no_trace_in_the_files(tmp_path: Path) -> None:
    path = tmp_path / "agent.sqlite3"
    outbox = Outbox(path)
    batch = Batch(uuid7(), "customers", 1, READ_AT, CONTENT.encode())
    outbox.add("customers", [batch], Position("1", None))
    assert CONTENT.encode() in path.read_bytes()

    outbox.forget(batch)

    assert all(CONTENT.encode() not in file.read_bytes() for file in tmp_path.iterdir())


def test_batch_and_position_are_saved_together(tmp_path: Path) -> None:
    outbox = Outbox(tmp_path / "agent.sqlite3")
    broken: Any = Position(None, None)  # type: ignore[arg-type]  # why: the second write must fail

    with pytest.raises(sqlite3.IntegrityError):
        outbox.add("customers", [Batch(uuid7(), "customers", 1, READ_AT, b"{}")], broken)

    assert outbox.counts() == (0, 0)


def test_second_copy_of_the_program_is_told_to_go(tmp_path: Path) -> None:
    with only_copy(tmp_path), pytest.raises(AlreadyRunningError), only_copy(tmp_path):
        pass

    with only_copy(tmp_path):
        """The first one has ended."""
