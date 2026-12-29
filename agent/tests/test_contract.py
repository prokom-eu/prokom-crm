"""What the program and the CRM agreed on. The tests of the CRM read the same file."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest

from prokom_agent import batches, crm
from prokom_agent.batches import Packer, Record
from prokom_agent.fake_subiekt import FakeSubiekt

CONTRACT: dict[str, Any] = json.loads(
    (Path(__file__).parents[2] / "shared/test-vectors/bridge-batch.json").read_text("utf8")
)
BATCH = CONTRACT["batch"]


def packer(skipped: list[tuple[str, str]]) -> Packer:
    return Packer(
        source=FakeSubiekt(),
        read_at=datetime.fromisoformat(BATCH["read_at"]),
        new_id=lambda: UUID(BATCH["id"]),
        skip=lambda source_id, reason: skipped.append((source_id, reason)),
    )


def test_program_sends_exactly_what_the_crm_expects() -> None:
    records = [Record(row["source_id"], row["content"]) for row in BATCH["records"]]

    (packed,) = packer([]).pack(records)

    assert json.loads(packed.body) == BATCH


def test_limits_are_the_agreed_ones() -> None:
    assert CONTRACT["limits"] == {
        "most_records": batches.MOST_RECORDS,
        "most_bytes": batches.MOST_BYTES,
        "longest_source_id": batches.LONGEST_SOURCE_ID,
    }
    assert CONTRACT["longest_answer"] == crm.LONGEST_ANSWER


@pytest.mark.parametrize("source_id", ["", "1" * 101])
def test_record_without_a_usable_number_does_not_spoil_the_batch(source_id: str) -> None:
    skipped: list[tuple[str, str]] = []

    (packed,) = packer(skipped).pack([Record(source_id, {}), Record("2", {})])

    assert packed.size == 1
    assert [reason for _, reason in skipped] == ["wrong_source_id"]
