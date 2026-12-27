"""Only `SystemClock` reads the system time (docs/05 §7), so every rule can be tested on any day."""

import subprocess
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[2]


def lint(source: str, file: str) -> str:
    result = subprocess.run(  # noqa: S603 why: fixed argv built from sys.executable, no user input
        [sys.executable, "-m", "ruff", "check", "--stdin-filename", file, "-"],
        cwd=BACKEND,
        input=source,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    return result.stdout


@pytest.mark.parametrize(
    "source",
    [
        "from django.utils import timezone\n\nNOW = timezone.now()\n",
        "from django.utils.timezone import now\n\nNOW = now()\n",
        "from datetime import UTC, datetime\n\nNOW = datetime.now(UTC)\n",
        "import datetime\n\nNOW = datetime.datetime.now(datetime.UTC)\n",
        "from django.utils import timezone\n\nTODAY = timezone.localdate()\n",
        "import time\n\nNOW = time.time()\n",
        "from django.db.models.functions import Now\n\nNOW = Now()\n",
    ],
)
@pytest.mark.parametrize("file", ["apps/offers/domain/rules.py", "core/events/models.py"])
def test_reading_the_system_time_is_banned(source: str, file: str) -> None:
    assert "TID251" in lint(source, file)


def test_system_clock_keeps_the_other_bans() -> None:
    source = "from django.views.decorators.cache import cache_page\n"

    assert "TID251" in lint(source, "core/calendar/clock.py")


def test_system_clock_may_read_it() -> None:
    file = "core/calendar/clock.py"

    assert "TID251" not in lint((BACKEND / file).read_text(encoding="utf-8"), file)
