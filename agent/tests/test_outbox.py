from pathlib import Path
from uuid import uuid7

from prokom_agent.batches import Batch
from prokom_agent.outbox import Outbox, Position

SECRET = "Hotel Halny (przykład)"


def test_memory_survives_a_restart(tmp_path: Path) -> None:
    path = tmp_path / "agent.sqlite3"
    batch = Batch(uuid7(), "customers", 1, b"{}")
    Outbox(path).add(batch, Position("7", None))

    after_restart = Outbox(path)

    assert after_restart.next_waiting() == batch
    assert after_restart.position("customers") == Position("7", None)


def test_sent_batch_leaves_no_trace_in_the_files(tmp_path: Path) -> None:
    path = tmp_path / "agent.sqlite3"
    outbox = Outbox(path)
    batch = Batch(uuid7(), "customers", 1, SECRET.encode())
    outbox.add(batch, Position("1", None))
    assert SECRET.encode() in path.read_bytes()

    outbox.forget(batch)

    assert all(SECRET.encode() not in file.read_bytes() for file in tmp_path.iterdir())


def test_batch_and_position_are_saved_together(tmp_path: Path) -> None:
    outbox = Outbox(tmp_path / "agent.sqlite3")
    batch = Batch(uuid7(), "customers", 1, b"{}")
    outbox.add(batch, Position("1", None))

    try:
        outbox.add(batch, Position("2", None))
    except Exception as error:  # noqa: BLE001 why: any failure of the database will do
        assert type(error).__name__ == "IntegrityError"

    assert outbox.position("customers") == Position("1", None)
