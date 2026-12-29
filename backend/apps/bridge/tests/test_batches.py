"""Batches from the company (step 0.7, KA 1 and 4)."""

from dataclasses import replace
from datetime import timedelta

import pytest

from apps.bridge.application.commands import accept_batch
from apps.bridge.application.dto import IncomingBatch
from apps.bridge.application.queries import client_states
from apps.bridge.application.receiving import receive
from apps.bridge.domain import batches
from apps.bridge.domain.batches import IncomingRecord, InvalidBatchError, UnknownBatchFormatError
from apps.bridge.models import Batch, BridgeClient, StagedRecord
from apps.bridge.tests.builders import HOTEL, batch, computer, program
from core.actions.application.idempotency import KeyReusedError
from core.auth.tests.builders import NOW
from core.calendar.clock import FixedClock
from core.events.models import Event

pytestmark = pytest.mark.django_db


@pytest.fixture
def office() -> BridgeClient:
    return computer()


def deliver(client: BridgeClient, delivered: IncomingBatch, *, hours: int = 0) -> None:
    clock = FixedClock(NOW + timedelta(hours=hours))
    ctx = program(f"{client.pk}:{delivered.label.number}", clock=clock)
    receive(ctx, client_id=client.pk, batch=delivered, program_version="0.1.0")


def test_records_wait_as_they_came(office: BridgeClient) -> None:
    delivered = batch(HOTEL, {"name": "Karczma Watra (przykład)", "nip": None})

    deliver(office, delivered)

    saved = Batch.objects.get()
    assert (saved.number, saved.kind, saved.size, saved.state) == (
        delivered.label.number,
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
    delivered = batch()

    deliver(office, delivered)
    deliver(office, delivered)

    assert Batch.objects.count() == StagedRecord.objects.count() == 1
    assert Event.objects.count() == 1


def test_number_of_a_batch_used_for_other_data_is_refused(office: BridgeClient) -> None:
    delivered = batch()
    deliver(office, delivered)

    with pytest.raises(KeyReusedError):
        deliver(office, batch({"name": "Inny"}, number=delivered.label.number))

    assert StagedRecord.objects.get().content == HOTEL


def test_two_computers_may_use_the_same_number(office: BridgeClient) -> None:
    delivered = batch()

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
    unknown = batch(**wrong)  # type: ignore[arg-type]  # why: fields from the table

    with pytest.raises(UnknownBatchFormatError) as refused:
        deliver(office, unknown)
    with pytest.raises(UnknownBatchFormatError):
        deliver(office, unknown)
    deliver(office, batch())

    assert refused.value.details["known_version"] == known
    kept = Batch.objects.get(number=unknown.label.number)
    assert (kept.state, kept.problem) == ("refused", "unknown_batch_format")
    assert not kept.records.exists()
    assert Event.objects.filter(type="bridge.batch_refused").count() == 1
    assert Batch.objects.filter(state="accepted").count() == 1


def test_refused_batch_goes_in_after_the_server_learns_the_format(
    office: BridgeClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    newer = batch(format_version=2)
    with pytest.raises(UnknownBatchFormatError):
        deliver(office, newer)

    monkeypatch.setattr(batches, "FORMATS", {"customers": 2})
    deliver(office, newer)

    saved = Batch.objects.get()
    assert (saved.state, saved.problem, saved.records.count()) == ("accepted", "", 1)


def test_batch_that_hides_a_record_or_is_too_long_is_refused(office: BridgeClient) -> None:
    twice = IncomingRecord("1", {"name": "Pierwszy"}), IncomingRecord("1", {"name": "Drugi"})
    nameless = (IncomingRecord("", {"name": "Bez numeru"}),)
    many = tuple(IncomingRecord(str(n), {}) for n in range(batches.MOST_RECORDS + 1))

    for records in (twice, nameless, many):
        with pytest.raises(InvalidBatchError):
            deliver(office, replace(batch(), records=records))

    assert not StagedRecord.objects.exists()


def test_log_holds_numbers_and_not_the_records(office: BridgeClient) -> None:
    deliver(office, batch())

    event = Event.objects.get()
    assert event.payload == {"data": {"kind": "customers", "size": 1}}
    assert "Halny" not in repr(batch())


def test_we_know_since_when_there_is_no_newer_data(office: BridgeClient) -> None:
    """A batch that waited for the network says when it was read, not when it came."""
    computer("Laptop serwisu", token="another-example-token")
    deliver(office, batch(read_at=NOW + timedelta(hours=1)), hours=1)
    deliver(office, replace(batch(read_at=NOW + timedelta(hours=2)), records=()), hours=5)
    with pytest.raises(UnknownBatchFormatError):
        deliver(office, batch(kind="horoscopes", read_at=NOW + timedelta(hours=9)), hours=9)

    laptop, server = client_states()

    assert (laptop.last_seen_at, laptop.data_until) == (None, {})
    assert server.data_until == {"customers": NOW + timedelta(hours=2)}
    assert server.last_seen_at == NOW + timedelta(hours=9)
    assert server.program_version == "0.1.0"


def test_clock_of_the_program_cannot_promise_data_from_the_future(office: BridgeClient) -> None:
    deliver(office, batch(read_at=NOW + timedelta(days=3000)))

    assert client_states()[0].data_until == {"customers": NOW}


@pytest.mark.parametrize("value", ["a\x00b", 1.5, ["a"], {"a": 1}])
def test_value_we_cannot_keep_is_refused_and_not_a_failure(
    office: BridgeClient, value: object
) -> None:
    """A failure would mean "later", and one such record would hold back the queue for ever."""
    with pytest.raises(InvalidBatchError):
        deliver(office, batch({"name": value}))

    assert Batch.objects.get().problem == "invalid_batch"


def test_failure_in_the_middle_saves_nothing(
    office: BridgeClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError

    monkeypatch.setattr(StagedRecord.objects, "bulk_create", broken)
    delivered = batch()
    with pytest.raises(RuntimeError):
        deliver(office, delivered)
    monkeypatch.undo()
    assert not Batch.objects.exists()

    accept_batch(program(), client_id=office.pk, batch=delivered, program_version="0.1.0")

    assert StagedRecord.objects.count() == 1
