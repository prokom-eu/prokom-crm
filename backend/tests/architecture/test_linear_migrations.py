"""KA6: two migrations of one app made on two branches collide in Git (ADR 0006)."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[2]
GIT = shutil.which("git") or "git"
MODEL = "from django.db import models\n\n\nclass {name}(models.Model):\n    pass\n"
SETTINGS = """
SECRET_KEY = "x"
INSTALLED_APPS = ["django_linear_migrations", "shop"]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
"""


def run(directory: Path, *command: str) -> subprocess.CompletedProcess[str]:
    environment = {
        **os.environ,
        "DJANGO_SETTINGS_MODULE": "shop_settings",
        "PYTHONPATH": str(directory),
        # why: the developer's own Git settings must not change the result.
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_SYSTEM": os.devnull,
    }
    return subprocess.run(  # noqa: S603 why: fixed commands of this test, no user input
        command, cwd=directory, env=environment, capture_output=True, text=True, check=False
    )


def git(directory: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    identity = ("-c", "user.name=Test", "-c", "user.email=test@example.com")
    return run(directory, GIT, *identity, *arguments)


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    shutil.copy(BACKEND.parent / ".gitattributes", tmp_path)
    git(tmp_path, "init", "-q", "-b", "main")
    return tmp_path


def commit_file(repository: Path, file: Path, text: str, *, branch: str) -> None:
    git(repository, "switch", "-q", "-C", branch, "main")
    file.write_text(text, encoding="utf-8")
    git(repository, "add", ".")
    git(repository, "commit", "-q", "-m", branch)


def test_max_migration_changed_on_two_branches_is_a_conflict(repository: Path) -> None:
    file = repository / "shop" / "migrations" / "max_migration.txt"
    file.parent.mkdir(parents=True)
    file.write_text("0001_initial\n", encoding="utf-8")
    git(repository, "add", ".")
    git(repository, "commit", "-q", "-m", "start")
    commit_file(repository, file, "0002_first\n", branch="first")
    commit_file(repository, file, "0002_second\n", branch="second")

    merge = git(repository, "merge", "first")

    assert merge.returncode != 0
    assert "CONFLICT" in merge.stdout
    assert "max_migration.txt" in merge.stdout


@pytest.mark.slow  # why: makemigrations runs three times, each in a fresh process
def test_makemigrations_on_two_branches_ends_in_a_conflict(repository: Path) -> None:
    def make_migrations() -> None:
        result = run(repository, sys.executable, "-m", "django", "makemigrations", "shop")
        assert result.returncode == 0, result.stderr

    app = repository / "shop"
    (app / "migrations").mkdir(parents=True)
    for package in (app, app / "migrations"):
        (package / "__init__.py").touch()
    (repository / "shop_settings.py").write_text(SETTINGS, encoding="utf-8")
    (app / "models.py").write_text(MODEL.format(name="Product"), encoding="utf-8")
    make_migrations()
    git(repository, "add", ".")
    git(repository, "commit", "-q", "-m", "start")
    for branch in ("first", "second"):
        git(repository, "switch", "-q", "-c", branch, "main")
        with (app / "models.py").open("a", encoding="utf-8") as models:
            models.write(f"\n\nclass {branch.title()}(models.Model):\n    pass\n")
        make_migrations()
        git(repository, "add", ".")
        git(repository, "commit", "-q", "-m", branch)

    merge = git(repository, "merge", "first")

    assert merge.returncode != 0
    assert "shop/migrations/max_migration.txt" in merge.stdout
