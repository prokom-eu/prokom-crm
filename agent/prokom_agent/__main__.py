"""`python -m prokom_agent settings.toml`: works until somebody stops it."""

import argparse
import logging
import sqlite3
import sys
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid7

from prokom_agent import VERSION
from prokom_agent.crm import Crm
from prokom_agent.fake_subiekt import FakeSubiekt
from prokom_agent.outbox import AlreadyRunningError, Outbox, only_copy
from prokom_agent.service import Agent, break_after
from prokom_agent.settings import InvalidSettingsError, read_settings

log = logging.getLogger("prokom_agent")


def main(arguments: Sequence[str], *, sleep: Callable[[float], None] = time.sleep) -> int:
    given = _options().parse_args(arguments)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    # why: it would write a line about every request.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    try:
        settings = read_settings(given.settings)
    except InvalidSettingsError as error:
        log.error("invalid_settings %s", error)  # noqa: TRY400
        return 2
    if not given.practice:
        log.error("no_source only --practice until step 0.8")
        return 2
    try:
        settings.data.mkdir(parents=True, exist_ok=True)
        # why: a separate memory, so the real source will not start where the invented one ended.
        outbox = Outbox(settings.data / "practice.sqlite3")
        if given.put_back:
            # Also while the program works: it will send them in its next round.
            log.info("put_back batches=%d", outbox.put_back())
            return 0
        with only_copy(settings.data), Crm(settings.crm) as crm:
            return _work(outbox, crm, sleep=None if given.once else sleep)
    except AlreadyRunningError:
        log.error("already_running")  # noqa: TRY400
    except (OSError, sqlite3.Error) as error:
        log.error("data_folder error=%s", type(error).__name__)  # noqa: TRY400
    return 2


def _work(outbox: Outbox, crm: Crm, *, sleep: Callable[[float], None] | None) -> int:
    log.info("start version=%s", VERSION)
    agent = Agent(
        sources=[FakeSubiekt()],
        outbox=outbox,
        crm=crm,
        now=lambda: datetime.now(UTC),
        new_id=uuid7,
    )
    if sleep is None:
        return 0 if _round(agent) else 1
    _work_until_stopped(agent, sleep)
    return 0


def _work_until_stopped(agent: Agent, sleep: Callable[[float], None]) -> None:
    failures = 0
    try:
        while True:
            failures = 0 if _round(agent) else failures + 1
            sleep(break_after(failures).total_seconds())
    except KeyboardInterrupt:
        log.info("stop")


def _round(agent: Agent) -> bool:
    """A failure nobody expected, e.g. a full disk, ends the round and not the program."""
    try:
        return agent.work()
    except Exception as error:  # noqa: BLE001 why: the next round starts from what was saved
        # why: only the name of the error; its message may quote a record.
        log.error("round_failed error=%s", type(error).__name__)  # noqa: TRY400
        return False


def _options() -> argparse.ArgumentParser:
    options = argparse.ArgumentParser(prog="prokom_agent")
    options.add_argument("settings", type=Path, help="plik z ustawieniami (.toml)")
    options.add_argument("--once", action="store_true", help="jedna runda i koniec")
    options.add_argument(
        "--put-back", action="store_true", help="przywróć do wysłania paczki odrzucone przez CRM"
    )
    options.add_argument(
        "--practice", action="store_true", help="wyślij zmyślonych klientów zamiast prawdziwych"
    )
    return options


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
