from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid7

import pytest

from prokom_agent.batches import Batch, Source
from prokom_agent.fake_subiekt import FakeSubiekt
from prokom_agent.outbox import Outbox
from prokom_agent.service import Agent


class FakeCrm:
    """Keeps accepted batches. `answers` are errors for the next calls; then all goes well."""

    def __init__(self) -> None:
        self.accepted: list[Batch] = []
        self.tried: list[UUID] = []
        self.answers: list[Exception | None] = []
        self.refuses: dict[UUID, Exception] = {}

    def send(self, batch: Batch) -> None:
        self.tried.append(batch.id)
        error = self.answers.pop(0) if self.answers else self.refuses.get(batch.id)
        if error:
            raise error
        self.accepted.append(batch)


class World:
    """The program with everything around it replaced."""

    def __init__(self, folder: Path) -> None:
        self.time = datetime(2027, 1, 4, 8, tzinfo=UTC)
        self.crm = FakeCrm()
        self.subiekt = FakeSubiekt()
        self.outbox = Outbox(folder / "agent.sqlite3")

    def agent(self, *sources: Source) -> Agent:
        return Agent(
            sources=sources or [self.subiekt],
            outbox=self.outbox,
            crm=self.crm,
            now=lambda: self.time,
            new_id=uuid7,
        )

    def next_day(self) -> None:
        self.time += timedelta(days=1)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


@pytest.fixture
def settings_file(tmp_path: Path) -> Callable[[str], Path]:
    def write(text: str) -> Path:
        path = tmp_path / "agent.toml"
        path.write_text(text, encoding="utf-8")
        return path

    return write
