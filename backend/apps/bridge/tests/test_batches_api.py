"""What the program hears (docs/08 §2)."""

import json
from pathlib import Path
from typing import Any

import pytest

from apps.bridge.api import machine_views
from apps.bridge.domain import batches
from apps.bridge.models import Batch, BridgeClient, StagedRecord
from apps.bridge.tests.api import letter, send
from apps.bridge.tests.builders import HOTEL, computer
from core.domain.ids import new_id
from core.events.models import Event

pytestmark = pytest.mark.django_db
CONTRACT: dict[str, Any] = json.loads(
    (Path(__file__).resolve().parents[4] / "shared/test-vectors/bridge-batch.json").read_text(
        "utf8"
    )
)


@pytest.fixture(autouse=True)
def office() -> BridgeClient:
    return computer()


def test_accepted_batch_is_named_in_the_answer(office: BridgeClient) -> None:
    sent = letter()

    response = send(sent)

    assert (response.status_code, response.json()) == (201, {"id": sent["id"]})
    assert StagedRecord.objects.get().content == HOTEL
    office.refresh_from_db()
    assert office.program_version == "0.1.0"


def test_batch_sent_twice_is_saved_once_and_answered_the_same() -> None:
    sent = letter()

    answers = [send(sent), send(sent)]

    assert [answer.json() for answer in answers] == [{"id": sent["id"]}] * 2
    assert Batch.objects.count() == StagedRecord.objects.count() == 1
    assert Event.objects.filter(type="bridge.batch_accepted").count() == 1


def test_two_computers_may_use_the_same_number() -> None:
    computer("Laptop serwisu", token="another-example-token")
    sent = letter()

    answers = [send(sent), send({**sent, "records": []}, token="another-example-token")]

    assert [answer.status_code for answer in answers] == [201, 201]
    assert Batch.objects.count() == 2


def test_number_used_for_other_data_is_409() -> None:
    sent = letter()
    send(sent)

    response = send({**sent, "records": []})

    assert (response.status_code, response.json()["code"]) == (409, "batch_number_reused")


def test_unknown_format_is_named_and_the_next_batch_goes_in() -> None:
    """Also with content that this version of the format could not have."""
    newer = letter(format_version=2, records=[{"source_id": "1", "content": {"a": [1.5]}}])

    refused, accepted = send(newer), send(letter())

    assert (refused.status_code, refused.json()["code"]) == (400, "unknown_batch_format")
    assert accepted.status_code == 201
    assert Batch.objects.get(state="refused").problem == "unknown_batch_format"


@pytest.mark.parametrize(
    "changes",
    [
        {"records": [{"source_id": "1", "content": {"price": 1.1}}]},
        {"records": [{"source_id": "", "content": {}}]},
        {"records": [{"source_id": "1", "content": {"name": "a\x00b"}}]},
        {"records": [{"source_id": "1"}]},
        {"records": [{"source_id": "1", "content": {}, "more": 1}]},
        {"records": ["1"]},
        {"records": None},
        {"id": "7"},
        {"kind": "Customers; drop"},
        {"kind": " customers"},
        {"read_at": "wczoraj"},
        {"read_at": None},
        {"read_at": "2027-01-04T09:00:00"},
        {"read_at": "0001-01-01T00:00:00+00:00"},
        {"more": 1},
    ],
)
def test_batch_that_cannot_be_read_is_400_with_a_code(changes: dict[str, object]) -> None:
    """The program sets such a batch aside; any other answer would stop its queue."""
    response = send(letter(**changes))

    assert (response.status_code, response.json()["code"]) == (400, "invalid_batch")
    assert not StagedRecord.objects.exists()


@pytest.mark.parametrize("broken", [{"source_id": "1" * 200, "content": {}}, "1"])
def test_refusal_is_short_enough_for_the_program(broken: object) -> None:
    """It takes a longer answer for one of a server on the way, and would repeat for ever."""
    response = send(letter(records=[broken] * 500))

    assert response.status_code == 400
    assert len(response.content) <= CONTRACT["longest_answer"]


def test_example_from_the_contract_goes_in() -> None:
    response = send(CONTRACT["batch"])

    assert (response.status_code, response.json()) == (201, {"id": CONTRACT["batch"]["id"]})
    assert StagedRecord.objects.count() == len(CONTRACT["batch"]["records"])


def test_limits_of_the_server_are_not_lower_than_those_of_the_program() -> None:
    limits = CONTRACT["limits"]

    assert limits["most_records"] <= batches.MOST_RECORDS
    assert limits["most_bytes"] < machine_views.LARGEST_BODY
    assert limits["longest_source_id"] == batches.LONGEST_SOURCE_ID


def test_answer_never_repeats_the_records() -> None:
    response = send(letter(records=[{"source_id": "1", "content": HOTEL, "more": "Halny"}]))

    assert response.status_code == 400
    assert "Halny" not in response.content.decode()


def test_too_large_batch_is_413_before_it_is_read(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(machine_views, "LARGEST_BODY", 100)
    monkeypatch.setattr(machine_views, "data_of", lambda *_: pytest.fail("read before refused"))

    response = send(letter())

    assert (response.status_code, response.json()["code"]) == (413, "batch_too_large")
    assert not Batch.objects.exists()


def test_computer_removed_while_it_was_sending_hears_later(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(machine_views, "client_with", lambda _token: (new_id(), True))

    assert send(letter()).status_code == 404
