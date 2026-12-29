"""The program as Windows starts it, up to the network."""

from collections.abc import Callable
from pathlib import Path

import httpx
import pytest

from prokom_agent.__main__ import main
from prokom_agent.outbox import Outbox

TOKEN = "example-token-of-one-computer"
SETTINGS = f'crm = "https://crm.example.test"\ntoken = "{TOKEN}"'

type Write = Callable[[str], Path]
type Answers = list[httpx.Response]


@pytest.fixture
def answers(monkeypatch: pytest.MonkeyPatch) -> Answers:
    """Answers of the CRM, one after another; the last one stays."""
    given = [httpx.Response(201)]
    client = httpx.Client

    def connected(**options: object) -> httpx.Client:
        def handle(_request: httpx.Request) -> httpx.Response:
            return given.pop(0) if len(given) > 1 else given[0]

        return client(**{**options, "transport": httpx.MockTransport(handle)})  # type: ignore[arg-type]  # why: the same options, one replaced

    monkeypatch.setattr(httpx, "Client", connected)
    return given


def test_one_round(settings_file: Write, answers: Answers) -> None:
    path = settings_file(SETTINGS)

    assert main([str(path), "--once"]) == 0
    answers[:] = [httpx.Response(503)]
    assert main([str(path), "--once"]) == 0, "nothing new to send today"
    assert Outbox(path.parent / "data" / "agent.sqlite3").counts() == (0, 0)


def test_refused_batches_can_be_sent_again(settings_file: Write, answers: Answers) -> None:
    path = settings_file(SETTINGS)
    answers[:] = [httpx.Response(400, json={"code": "unknown_batch_format"})]
    main([str(path), "--once"])
    outbox = Outbox(path.parent / "data" / "agent.sqlite3")
    assert outbox.counts() == (0, 1)

    answers[:] = [httpx.Response(201)]
    main([str(path), "--once", "--put-back"])

    assert outbox.counts() == (0, 0)


def test_program_works_until_stopped_and_slows_down_without_the_crm(
    settings_file: Write, answers: Answers
) -> None:
    breaks: list[float] = []

    def sleep(seconds: float) -> None:
        breaks.append(seconds)
        if len(breaks) == 3:
            raise KeyboardInterrupt

    answers[:] = [httpx.Response(503), httpx.Response(503), httpx.Response(201)]

    assert main([str(settings_file(SETTINGS))], sleep=sleep) == 0
    assert breaks == [60, 120, 300]


@pytest.mark.usefixtures("answers")
def test_wrong_settings_stop_the_program(
    settings_file: Write, caplog: pytest.LogCaptureFixture
) -> None:
    assert main([str(settings_file(f'crm = "http://x"\ntoken = "{TOKEN}"')), "--once"]) == 2
    assert "crm" in caplog.text
    assert TOKEN not in caplog.text
