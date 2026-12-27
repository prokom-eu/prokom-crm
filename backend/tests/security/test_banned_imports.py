"""Ruff refuses imports that would weaken access control."""

import subprocess
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    "source",
    [
        "from django.views.decorators.cache import cache_page\n",
        "from django.middleware.cache import CacheMiddleware\n",
    ],
)
def test_page_cache_is_banned(source: str) -> None:
    """It would answer an anonymous user with a page prepared for an employee."""
    result = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--stdin-filename", "apps/planted.py", "-"],
        cwd=BACKEND,
        input=source,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )

    assert "TID251" in result.stdout
