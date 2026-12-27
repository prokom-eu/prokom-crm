import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from celery import current_app

from config import celery_app

BACKEND = Path(__file__).resolve().parents[2]


def test_celery_uses_django_settings() -> None:
    assert current_app.main == celery_app.main == "prokom_crm"
    assert celery_app.conf.task_always_eager is True


# why: reads the settings instead of running the `celery` command, which takes seconds to load.
READ_SETTINGS = "from config import celery_app; print(celery_app.conf.broker_url)"


@pytest.mark.parametrize("target", ["dev-worker", "dev-beat"])
def test_celery_of_make_dev_finds_its_settings(target: str) -> None:
    """pytest sets DJANGO_SETTINGS_MODULE itself, so only a separate process shows it is missing."""
    makefile = (BACKEND.parent / "Makefile").read_text(encoding="utf-8")
    recipe = re.search(rf"^{target}:\n\t(.+)$", makefile, re.MULTILINE)
    assert recipe
    settings = re.search(r"DJANGO_SETTINGS_MODULE=(\S+) uv run celery", recipe[1])
    assert settings

    result = subprocess.run(  # noqa: S603 why: fixed argv built from sys.executable
        [sys.executable, "-c", READ_SETTINGS],
        cwd=BACKEND,
        env={**os.environ, "DJANGO_SETTINGS_MODULE": settings[1], "PYTHONUTF8": "1"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("redis://")
