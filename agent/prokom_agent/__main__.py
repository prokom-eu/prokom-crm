"""`python -m prokom_agent settings.toml`: works until somebody stops it."""

import argparse
import logging
import sys
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid7

from prokom_agent import VERSION
from prokom_agent.crm import Crm
from prokom_agent.fake_subiekt import FakeSubiekt
from prokom_agent.outbox import Outbox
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
    settings.data.mkdir(parents=True, exist_ok=True)
    outbox = Outbox(settings.data / "agent.sqlite3")
    if given.put_back:
        log.info("put_back batches=%d", outbox.put_back())
    log.info("start version=%s", VERSION)
    with Crm(settings.crm) as crm:
        agent = Agent(
            # Until step 0.8 there is no real reading, so the program sends invented customers.
            sources=[FakeSubiekt()],
            outbox=outbox,
            crm=crm,
            now=lambda: datetime.now(UTC),
            new_id=uuid7,
        )
        if given.once:
            return 0 if agent.work() else 1
        _work_until_stopped(agent, sleep)
    return 0


def _work_until_stopped(agent: Agent, sleep: Callable[[float], None]) -> None:
    failures = 0
    try:
        while True:
            failures = 0 if agent.work() else failures + 1
            sleep(break_after(failures).total_seconds())
    except KeyboardInterrupt:
        log.info("stop")


def _options() -> argparse.ArgumentParser:
    options = argparse.ArgumentParser(prog="prokom_agent")
    options.add_argument("settings", type=Path, help="plik z ustawieniami (.toml)")
    options.add_argument("--once", action="store_true", help="jedna runda i koniec")
    options.add_argument(
        "--put-back", action="store_true", help="wyślij jeszcze raz paczki odrzucone przez CRM"
    )
    return options


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
