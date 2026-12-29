import json
import logging
from datetime import timedelta
from typing import Any

import pytest

from prokom_agent.batches import LARGEST_BATCH, Batch, Page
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
    source = customers(2 * LARGEST_BATCH + 1)
    world.agent(source).work()

    assert [batch.size for batch in world.crm.accepted] == [LARGEST_BATCH, LARGEST_BATCH, 1]
    assert names(world.crm.accepted) == [row["name"] for row in source.customers]


def test_after_a_break_in_the_network_waiting_batches_go_in_order(world: Any) -> None:
    source = customers(LARGEST_BATCH + 1)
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
    source = customers(LARGEST_BATCH + 1)
    world.crm.answers = [BatchRefusedError("unknown_batch_format")]

    assert world.agent(source).work()

    assert names(world.crm.accepted) == [f"Klient {LARGEST_BATCH}"]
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


def test_break_grows_with_failures_but_has_an_end() -> None:
    assert break_after(0) == BETWEEN_ROUNDS
    assert [break_after(n) for n in (1, 2, 3)] == [timedelta(minutes=m) for m in (1, 2, 4)]
    assert break_after(1000) == timedelta(minutes=30)
