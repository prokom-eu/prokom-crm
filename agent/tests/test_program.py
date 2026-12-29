"""The program as Windows starts it, up to the network."""

import json
import sqlite3
from collections.abc import Callable
from pathlib import Path

import httpx
import pytest

from prokom_agent.__main__ import main
from prokom_agent.outbox import Outbox

TOKEN = "example-token-of-one-computer"
SETTINGS = f'crm = "https://crm.example.test"\ntoken = "{TOKEN}"'

type Write = Callable[[str], Path]
type Answers = list[int]


@pytest.fixture
def answers(monkeypatch: pytest.MonkeyPatch) -> Answers:
    """Answers of the CRM, one after another; the last one stays."""
    given = [201]
    client = httpx.Client

    def connected(**options: object) -> httpx.Client:
        def handle(request: httpx.Request) -> httpx.Response:
            status = given.pop(0) if len(given) > 1 else given[0]
            named = {"id": json.loads(request.content)["id"], "code": "unknown_batch_format"}
            return httpx.Response(status, json=named)

        return client(**{**options, "transport": httpx.MockTransport(handle)})  # type: ignore[arg-type]  # why: the same options, one replaced

    monkeypatch.setattr(httpx, "Client", connected)
    return given


def test_one_round(settings_file: Write, answers: Answers) -> None:
    path = settings_file(SETTINGS)

    assert main([str(path), "--practice", "--once"]) == 0
    answers[:] = [503]
    assert main([str(path), "--practice", "--once"]) == 0, "nothing new to send today"
    assert Outbox(path.parent / "data" / "practice.sqlite3").counts() == (0, 0)


def test_refused_batches_can_be_sent_again(settings_file: Write, answers: Answers) -> None:
    path = settings_file(SETTINGS)
    answers[:] = [400]
    main([str(path), "--practice", "--once"])
    outbox = Outbox(path.parent / "data" / "practice.sqlite3")
    assert outbox.counts() == (0, 1)

    answers[:] = [201]
    main([str(path), "--practice", "--once", "--put-back"])

    assert outbox.counts() == (0, 0)


def test_program_works_until_stopped_and_slows_down_without_the_crm(
    settings_file: Write, answers: Answers
) -> None:
    breaks: list[float] = []

    def sleep(seconds: float) -> None:
        breaks.append(seconds)
        if len(breaks) == 3:
            raise KeyboardInterrupt

    answers[:] = [503, 503, 201]

    assert main([str(settings_file(SETTINGS)), "--practice"], sleep=sleep) == 0
    assert breaks == [60, 120, 300]


@pytest.mark.usefixtures("answers")
def test_wrong_settings_stop_the_program(
    settings_file: Write, caplog: pytest.LogCaptureFixture
) -> None:
    assert (
        main([str(settings_file(f'crm = "http://x"\ntoken = "{TOKEN}"')), "--practice", "--once"])
        == 2
    )
    assert "crm" in caplog.text
    assert TOKEN not in caplog.text


def test_without_a_real_source_it_sends_invented_customers_only_when_told_to(
    settings_file: Write, caplog: pytest.LogCaptureFixture
) -> None:
    assert main([str(settings_file(SETTINGS)), "--once"]) == 2
    assert "no_source" in caplog.text


@pytest.mark.usefixtures("answers")
def test_failure_nobody_expected_ends_the_round_and_not_the_program(
    settings_file: Write, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def full_disk(*_args: object, **_kwargs: object) -> int:
        raise sqlite3.OperationalError("Hotel Halny (przykład)")

    monkeypatch.setattr(Outbox, "drop_refused", full_disk)

    assert main([str(settings_file(SETTINGS)), "--practice", "--once"]) == 1
    assert "round_failed error=OperationalError" in caplog.text
    assert "Halny" not in caplog.text
