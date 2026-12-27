import os
import re
import subprocess
import sys
from pathlib import Path

from celery import current_app

from config import celery_app

BACKEND = Path(__file__).resolve().parents[2]


def test_celery_uses_django_settings() -> None:
    assert current_app.main == celery_app.main == "prokom_crm"
    assert celery_app.conf.task_always_eager is True


def test_worker_of_make_dev_finds_its_settings() -> None:
    """pytest sets DJANGO_SETTINGS_MODULE itself, so only a separate process shows it is missing."""
    makefile = (BACKEND.parent / "Makefile").read_text(encoding="utf-8")
    recipe = re.search(r"^dev-worker:\n\t(.+)$", makefile, re.MULTILINE)
    assert recipe
    settings = re.search(r"DJANGO_SETTINGS_MODULE=(\S+) uv run celery", recipe[1])
    assert settings

    result = subprocess.run(
        [sys.executable, "-m", "celery", "-A", "config", "report"],
        cwd=BACKEND,
        env={**os.environ, "DJANGO_SETTINGS_MODULE": settings[1], "PYTHONUTF8": "1"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )

    assert result.returncode == 0, result.stderr
