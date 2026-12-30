"""Batches from the company (step 0.7, KA 1 and 4)."""

from dataclasses import replace
from datetime import timedelta

import pytest

from apps.bridge.application.commands import BatchNumberReusedError, accept_batch, refuse_batch
from apps.bridge.application.dto import SentBatch
from apps.bridge.application.queries import client_states
from apps.bridge.application.receiving import receive
from apps.bridge.domain import batches
from apps.bridge.domain.batches import InvalidBatchError, UnknownBatchFormatError
from apps.bridge.models import Batch, BridgeClient, StagedRecord
from apps.bridge.tests.builders import HOTEL, batch, computer, program, sent
from core.auth.tests.builders import NOW
from core.calendar.clock import FixedClock
from core.events.models import Event

pytestmark = pytest.mark.django_db


@pytest.fixture
def office() -> BridgeClient:
    return computer()


def deliver(client: BridgeClient, delivered: SentBatch, *, hours: int = 0) -> None:
    clock = FixedClock(NOW + timedelta(hours=hours))
    ctx = program(f"{client.pk}:{delivered.number}", clock=clock)
    receive(ctx, client_id=client.pk, sent=delivered, program_version="0.1.0")


def test_records_wait_as_they_came(office: BridgeClient) -> None:
    delivered = sent(HOTEL, {"name": "Karczma Watra (przykład)", "nip": None})

    deliver(office, delivered)

    saved = Batch.objects.get()
    assert (saved.number, saved.kind, saved.size, saved.state) == (
        delivered.number,
        "customers",
        2,
        "accepted",
    )
    records = StagedRecord.objects.order_by("source_id")
    assert [(one.source_id, one.content) for one in records] == [
        ("1", HOTEL),
        ("2", {"name": "Karczma Watra (przykład)", "nip": None}),
    ]


def test_batch_sent_twice_is_saved_once(office: BridgeClient) -> None:
    delivered = sent()

    deliver(office, delivered)
    deliver(office, delivered)

    assert Batch.objects.count() == StagedRecord.objects.count() == 1
    assert Event.objects.count() == 1


def test_number_of_a_batch_used_for_other_data_is_refused(office: BridgeClient) -> None:
    delivered = sent()
    deliver(office, delivered)

    with pytest.raises(BatchNumberReusedError):
        deliver(office, sent({"name": "Inny"}, number=delivered.number))

    assert StagedRecord.objects.get().content == HOTEL


def test_two_computers_may_use_the_same_number(office: BridgeClient) -> None:
    delivered = sent()

    deliver(office, delivered)
    deliver(computer("Laptop serwisu", token="another-example-token"), delivered)

    assert Batch.objects.count() == 2


@pytest.mark.parametrize(
    ("wrong", "known"),
    [({"format_version": 2}, 1), ({"kind": "horoscopes"}, None)],
)
def test_unknown_format_is_refused_and_remembered_and_the_next_batch_goes_in(
    office: BridgeClient, wrong: dict[str, object], known: int | None
) -> None:
    unknown = sent(**wrong)  # type: ignore[arg-type]  # why: fields from the table

    with pytest.raises(UnknownBatchFormatError) as refused:
        deliver(office, unknown)
    with pytest.raises(UnknownBatchFormatError):
        deliver(office, unknown)
    deliver(office, sent())

    assert refused.value.details["known_version"] == known
    kept = Batch.objects.get(number=unknown.number)
    assert (kept.state, kept.problem) == ("refused", "unknown_batch_format")
    assert not kept.records.exists()
    assert Event.objects.filter(type="bridge.batch_refused").count() == 1
    assert Batch.objects.filter(state="accepted").count() == 1


def test_refused_batch_goes_in_after_the_server_learns_the_format(
    office: BridgeClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    newer = sent(format_version=2)
    with pytest.raises(UnknownBatchFormatError):
        deliver(office, newer)

    monkeypatch.setattr(batches, "FORMATS", {"customers": 2})
    deliver(office, newer)

    saved = Batch.objects.get()
    assert (saved.state, saved.problem, saved.records.count()) == ("accepted", "", 1)


def row(source_id: object = "1", **changes: object) -> dict[str, object]:
    return {"source_id": source_id, "content": {"name": "Pierwszy"}, **changes}


@pytest.mark.parametrize(
    "rows",
    [
        [row(), row(content={"name": "Drugi"})],
        [row("")],
        [row("1" * (batches.LONGEST_SOURCE_ID + 1))],
        [row("1\x00")],
        [row(1)],
        [row(content=None)],
        [row(more=1)],
        [{"source_id": "1"}],
        [row(str(number)) for number in range(batches.MOST_RECORDS + 1)],
    ],
)
def test_batch_that_hides_a_record_or_is_too_long_is_refused(
    office: BridgeClient, rows: list[dict[str, object]]
) -> None:
    with pytest.raises(InvalidBatchError):
        deliver(office, replace(sent(), rows=rows))

    assert not StagedRecord.objects.exists()
    assert Batch.objects.get().problem == "invalid_batch"


def test_batch_whose_answer_got_lost_stays_accepted(
    office: BridgeClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """In the meantime both the server and the program have been updated."""
    delivered = sent()
    deliver(office, delivered)

    monkeypatch.setattr(batches, "FORMATS", {"customers": 2})
    ctx = program(f"{office.pk}:{delivered.number}")
    receive(ctx, client_id=office.pk, sent=delivered, program_version="0.2.0")

    saved = Batch.objects.get()
    assert (saved.state, saved.records.count()) == ("accepted", 1)
    assert Event.objects.count() == 1


def test_refused_batch_repeated_by_a_newer_program_hears_the_same(office: BridgeClient) -> None:
    unknown = sent(format_version=2)
    for version in ("0.1.0", "0.2.0"):
        with pytest.raises(UnknownBatchFormatError):
            receive(
                program(f"{office.pk}:{unknown.number}"),
                client_id=office.pk,
                sent=unknown,
                program_version=version,
            )

    assert Event.objects.count() == 1


def test_accepted_batch_cannot_become_a_refused_one(office: BridgeClient) -> None:
    accepted = batch()
    accept_batch(program(), client_id=office.pk, batch=accepted, program_version="0.1.0")

    with pytest.raises(BatchNumberReusedError):
        refuse_batch(
            program(),
            client_id=office.pk,
            label=accepted.label,
            size=1,
            problem="invalid_batch",
            program_version="0.1.0",
        )

    assert Batch.objects.get().state == "accepted"


def test_spaces_in_a_number_of_the_source_stay(office: BridgeClient) -> None:
    deliver(office, replace(sent(), rows=[row("AB"), row("AB ")]))

    assert {one.source_id for one in StagedRecord.objects.all()} == {"AB", "AB "}


def test_log_holds_numbers_and_not_the_records(office: BridgeClient) -> None:
    deliver(office, sent())

    event = Event.objects.get()
    assert event.payload == {"data": {"kind": "customers", "size": 1}}
    assert "Halny" not in repr(sent())


def test_we_know_since_when_there_is_no_newer_data(office: BridgeClient) -> None:
    """A batch that waited for the network says when it was read, not when it came."""
    computer("Laptop serwisu", token="another-example-token")
    deliver(office, sent(read_at=NOW + timedelta(hours=1)), hours=1)
    deliver(office, replace(sent(read_at=NOW + timedelta(hours=2)), rows=()), hours=5)
    with pytest.raises(UnknownBatchFormatError):
        deliver(office, sent(kind="horoscopes", read_at=NOW + timedelta(hours=9)), hours=9)

    laptop, server = client_states()

    assert (laptop.last_seen_at, laptop.data_until) == (None, {})
    assert server.data_until == {"customers": NOW + timedelta(hours=2)}
    assert server.last_seen_at == NOW + timedelta(hours=9)
    assert server.program_version == "0.1.0"


def test_clock_of_the_program_cannot_promise_data_from_the_future(office: BridgeClient) -> None:
    deliver(office, sent(read_at=NOW + timedelta(days=3000)))

    assert client_states()[0].data_until == {"customers": NOW}


@pytest.mark.parametrize("value", ["a\x00b", 1.5, ["a"], {"a": 1}])
def test_value_we_cannot_keep_is_refused_and_not_a_failure(
    office: BridgeClient, value: object
) -> None:
    """A failure would mean "later", and one such record would hold back the queue for ever."""
    with pytest.raises(InvalidBatchError):
        deliver(office, sent({"name": value}))

    assert Batch.objects.get().problem == "invalid_batch"


def test_failure_in_the_middle_saves_nothing(
    office: BridgeClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError

    monkeypatch.setattr(StagedRecord.objects, "bulk_create", broken)
    delivered = sent()
    with pytest.raises(RuntimeError):
        deliver(office, delivered)
    monkeypatch.undo()
    assert not Batch.objects.exists()

    deliver(office, delivered)

    assert StagedRecord.objects.count() == 1
