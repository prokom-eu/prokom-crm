import json
import logging
from datetime import timedelta
from typing import Any

import pytest

from prokom_agent.batches import MOST_BYTES, MOST_RECORDS, Batch, Page, Record
from prokom_agent.crm import BatchRefusedError, CrmUnavailableError, TokenRefusedError
from prokom_agent.fake_subiekt import FakeSubiekt
from prokom_agent.service import BETWEEN_ROUNDS, KEEP_REFUSED, break_after

NO_NETWORK = CrmUnavailableError("ConnectError")


def read(batch: Batch) -> dict[str, Any]:
    content: dict[str, Any] = json.loads(batch.body)
    return content


def names(batches: list[Batch]) -> list[str]:
    return [record["content"]["name"] for batch in batches for record in read(batch)["records"]]


def customers(count: int) -> FakeSubiekt:
    return FakeSubiekt([{"name": f"Klient {number}"} for number in range(count)])


def test_batch_says_what_it_is_and_carries_the_records(world: Any) -> None:
    assert world.agent().work()

    [batch] = world.crm.accepted
    content = read(batch)
    assert (content["id"], content["kind"], content["format_version"]) == (
        str(batch.id),
        "customers",
        1,
    )
    assert [record["source_id"] for record in content["records"]] == ["1", "2", "3"]
    assert content["records"][0]["content"]["name"] == "Hotel Halny (przykład)"


def test_source_is_read_once_a_day_and_only_new_records_travel(world: Any) -> None:
    world.agent().work()
    world.subiekt.customers.append({"name": "Nowy klient"})
    world.agent().work()
    world.time += timedelta(hours=23)
    world.agent().work()
    assert len(world.crm.accepted) == 1

    world.next_day()
    world.agent().work()

    assert names(world.crm.accepted[1:]) == ["Nowy klient"]


def test_day_without_changes_still_tells_the_crm_that_the_source_was_read(world: Any) -> None:
    world.agent().work()
    world.next_day()
    world.agent().work()

    assert read(world.crm.accepted[1])["records"] == []


def test_long_list_travels_in_many_batches(world: Any) -> None:
    source = customers(2 * MOST_RECORDS + 1)
    world.agent(source).work()

    assert [batch.size for batch in world.crm.accepted] == [MOST_RECORDS, MOST_RECORDS, 1]
    assert names(world.crm.accepted) == [row["name"] for row in source.customers]


def test_after_a_break_in_the_network_waiting_batches_go_in_order(world: Any) -> None:
    source = customers(MOST_RECORDS + 1)
    for _day in range(3):
        world.crm.answers = [NO_NETWORK]
        assert not world.agent(source).work()
        source.customers.append({"name": f"Klient {len(source.customers)}"})
        world.next_day()
    assert world.crm.accepted == []

    assert world.agent(source).work()

    assert names(world.crm.accepted) == [row["name"] for row in source.customers]
    assert world.outbox.counts() == (0, 0)


def test_batch_without_an_answer_is_sent_again_under_the_same_identifier(world: Any) -> None:
    world.crm.answers = [NO_NETWORK]
    world.agent().work()
    world.agent().work()

    assert len(world.crm.tried) == 2
    assert len(set(world.crm.tried)) == 1


def test_refused_batch_does_not_stop_the_next_ones(world: Any) -> None:
    source = customers(MOST_RECORDS + 1)
    world.crm.answers = [BatchRefusedError("unknown_batch_format")]

    assert world.agent(source).work()

    assert names(world.crm.accepted) == [f"Klient {MOST_RECORDS}"]
    assert world.outbox.counts() == (0, 1)


def test_refused_batch_returns_when_somebody_asks_for_it(world: Any) -> None:
    world.crm.answers = [BatchRefusedError("unknown_batch_format")]
    world.agent().work()
    world.agent().work()
    assert world.crm.accepted == []

    assert world.outbox.put_back() == 1
    world.agent().work()

    assert len(world.crm.accepted) == 1


def test_refused_batch_does_not_lie_on_the_computer_for_ever(
    world: Any, caplog: pytest.LogCaptureFixture
) -> None:
    world.crm.answers = [BatchRefusedError("unknown_batch_format")]
    world.agent().work()
    world.time += KEEP_REFUSED
    world.agent().work()
    assert world.outbox.counts() == (0, 1)

    world.time += timedelta(seconds=1)
    world.agent().work()

    assert world.outbox.counts() == (0, 0)
    assert "refused_too_long_ago dropped=1" in caplog.text
    assert names(world.crm.accepted[-1:]) == [row["name"] for row in world.subiekt.customers]


def test_without_the_crm_nothing_new_is_read(world: Any) -> None:
    for _day in range(5):
        world.crm.answers = [NO_NETWORK]
        world.agent().work()
        world.next_day()

    assert world.outbox.counts() == (1, 0)


def test_refused_token_keeps_everything_for_later(world: Any) -> None:
    world.crm.answers = [TokenRefusedError()]

    assert not world.agent().work()
    assert world.outbox.counts() == (1, 0)

    assert world.agent().work()
    assert world.outbox.counts() == (0, 0)


class BrokenSource:
    kind = "products"
    format_version = 1

    def __init__(self) -> None:
        self.pages = 0

    def read(self, after: str | None, limit: int) -> Page:  # noqa: ARG002 why: the port
        self.pages += 1
        if self.pages > 1:
            raise RuntimeError("wiersz: Hotel Halny (przykład), 1111111111")
        return Page((), "1", is_last=False)


def test_broken_source_does_not_stop_the_others_and_continues_where_it_stopped(world: Any) -> None:
    broken = BrokenSource()

    assert world.agent(broken, world.subiekt).work()

    assert [batch.kind for batch in world.crm.accepted] == ["products", "customers"]
    position = world.outbox.position("products")
    assert (position.cursor, position.read_at) == ("1", None)


def test_logs_hold_numbers_and_never_the_records(
    world: Any, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    world.crm.answers = [BatchRefusedError("unknown_batch_format"), NO_NETWORK]
    world.agent(world.subiekt, BrokenSource()).work()
    world.crm.answers = [TokenRefusedError()]
    world.agent().work()
    world.agent().work()

    assert "read kind=customers records=3" in caplog.text
    assert "batch_refused" in caplog.text
    assert "read_failed kind=products error=RuntimeError" in caplog.text
    assert "crm_unavailable reason=ConnectError" in caplog.text
    assert "token_refused" in caplog.text
    for customer in world.subiekt.customers:
        for value in filter(None, customer.values()):
            assert str(value) not in caplog.text


def test_batch_says_when_the_source_was_read_and_not_when_it_arrived(world: Any) -> None:
    morning = world.time.isoformat()
    world.crm.answers = [NO_NETWORK]
    world.agent().work()
    world.next_day()
    world.agent().work()

    assert [read(batch)["read_at"] for batch in world.crm.accepted] == [
        morning,
        world.time.isoformat(),
    ]


def test_large_records_travel_in_smaller_batches(world: Any) -> None:
    note = "ż" * (MOST_BYTES // 5)
    source = FakeSubiekt([{"name": str(number), "note": note} for number in range(5)])

    world.agent(source).work()

    assert [batch.size for batch in world.crm.accepted] == [2, 2, 1]
    assert all(len(batch.body) < 1_000_000 for batch in world.crm.accepted)
    assert names(world.crm.accepted) == ["0", "1", "2", "3", "4"]


def test_record_that_cannot_travel_does_not_hold_back_the_others(
    world: Any, caplog: pytest.LogCaptureFixture
) -> None:
    source = FakeSubiekt(
        [{"name": "\ud800"}, {"name": "x" * MOST_BYTES}, {"name": "a\x00b"}, {"name": "Dobry"}]
    )

    world.agent(source).work()

    assert names(world.crm.accepted) == ["Dobry"]
    assert "record_skipped kind=customers source_id='1' reason=broken_text" in caplog.text
    assert "record_skipped kind=customers source_id='3' reason=broken_text" in caplog.text
    assert "record_skipped kind=customers source_id=2 reason=too_large" in caplog.text


def test_clock_that_went_back_does_not_stop_the_reading(
    world: Any, caplog: pytest.LogCaptureFixture
) -> None:
    world.time += timedelta(days=3000)
    world.agent().work()
    world.time -= timedelta(days=3000)

    world.agent().work()

    assert len(world.crm.accepted) == 2
    assert "clock_went_back kind=customers" in caplog.text


def test_source_that_stands_still_is_not_read_for_ever(
    world: Any, caplog: pytest.LogCaptureFixture
) -> None:
    class Stuck(FakeSubiekt):
        def read(self, after: str | None, limit: int) -> Page:  # noqa: ARG002 why: the port
            return Page((), "1", is_last=False)

    world.agent(Stuck()).work()

    assert "read_failed kind=customers error=StuckSourceError" in caplog.text
    assert len(world.crm.accepted) == 1


def test_broken_reading_continues_in_the_next_round_and_not_the_next_day(world: Any) -> None:
    class BreaksOnce(FakeSubiekt):
        def read(self, after: str | None, limit: int) -> Page:
            if after and not world.crm.accepted:
                raise ConnectionError
            return super().read(after, limit)

    source = BreaksOnce(customers(MOST_RECORDS + 1).customers)
    world.agent(source).work()
    assert [batch.size for batch in world.crm.accepted] == [MOST_RECORDS]

    world.agent(source).work()

    assert names(world.crm.accepted) == [row["name"] for row in source.customers]


def test_batch_that_cannot_get_through_is_an_error_after_a_day(
    world: Any, caplog: pytest.LogCaptureFixture
) -> None:
    world.crm.answers = [CrmUnavailableError("HTTP 500")] * 2
    world.agent().work()
    assert "batch_stuck" not in caplog.text

    world.time += timedelta(hours=25)
    world.agent().work()

    assert "batch_stuck" in caplog.text
    assert world.outbox.counts() == (1, 0)


def test_shorter_list_ends_the_reading(world: Any) -> None:
    world.agent().work()
    world.subiekt.customers.pop()
    world.next_day()
    world.agent().work()

    assert read(world.crm.accepted[1])["records"] == []


def test_record_never_shows_when_something_is_printed() -> None:
    assert "Halny" not in repr(Record("1", {"name": "Hotel Halny (przykład)"}))


def test_break_grows_with_failures_but_has_an_end() -> None:
    assert break_after(0) == BETWEEN_ROUNDS
    assert [break_after(n) for n in (1, 2, 3)] == [timedelta(minutes=m) for m in (1, 2, 4)]
    assert break_after(1000) == timedelta(minutes=30)
