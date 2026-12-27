"""Import contracts (docs/03 §3): the code keeps them and each one catches a planted violation.

import-linter ignores module names that do not exist, so a typo in the configuration would turn
a contract off without any error. The planted violations prove that every contract bites.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[2]
CONTRACT_COUNT = 4
ALL_KEPT = f"Contracts: {CONTRACT_COUNT} kept, 0 broken."

# why: `python -m importlinter.cli` exits 0 without linting (the module has no __main__ block).
RUN_LINT_IMPORTS = "from importlinter.cli import lint_imports_command; lint_imports_command()"
# Two example apps with every layer, so the contracts have something to look at.
EXAMPLE_MODULES = [
    f"apps.{app}.{layer}"
    for app in ("offers", "cases")
    for layer in (
        "domain.rules",
        "application.commands",
        "infrastructure.adapter",
        "api.views",
        "models",
        "tasks",
    )
]


def lint_imports(project: Path) -> subprocess.CompletedProcess[str]:
    # why: a subprocess, because grimp would resolve the already imported real packages.
    return subprocess.run(  # noqa: S603 why: fixed argv built from sys.executable, no user input
        [sys.executable, "-c", RUN_LINT_IMPORTS, "--config", "pyproject.toml", "--no-cache"],
        cwd=project,
        env={**os.environ, "PYTHONPATH": str(project), "PYTHONIOENCODING": "utf-8"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def plant(project: Path, module: str, source: str) -> None:
    *packages, name = module.split(".")
    directory = project
    for package in packages:
        directory /= package
        directory.mkdir(exist_ok=True)
        (directory / "__init__.py").touch()
    (directory / f"{name}.py").write_text(source, encoding="utf-8")


@pytest.fixture
def project(tmp_path: Path) -> Path:
    shutil.copy(BACKEND / "pyproject.toml", tmp_path)
    for package in ("core", "apps", "config"):
        shutil.copytree(
            BACKEND / package,
            tmp_path / package,
            ignore=shutil.ignore_patterns("__pycache__", "tests", "migrations"),
        )
    for module in EXAMPLE_MODULES:
        plant(tmp_path, module, "")
    return tmp_path


def test_current_code_keeps_every_contract() -> None:
    result = lint_imports(BACKEND)

    assert result.returncode == 0, result.stdout + result.stderr
    assert ALL_KEPT in result.stdout


def test_allowed_directions_keep_every_contract(project: Path) -> None:
    plant(project, "apps.offers.api.planted", "import apps.offers.application.commands\n")
    plant(project, "apps.offers.tasks", "import apps.offers.application.commands\n")
    plant(
        project, "apps.offers.infrastructure.planted", "import apps.offers.application.commands\n"
    )
    plant(project, "apps.offers.application.planted", "import config.container\n")
    plant(project, "core.application.planted", "import config.container\n")
    plant(project, "apps.offers.domain.planted", "import decimal\nimport core.domain\n")
    plant(project, "config.container", "import apps.offers.infrastructure.adapter\n")

    result = lint_imports(project)

    assert ALL_KEPT in result.stdout, result.stdout + result.stderr


@pytest.mark.parametrize(
    ("contract", "module", "imported"),
    [
        ("domain-is-pure", "apps.offers.domain.planted", "django"),
        ("domain-is-pure", "apps.offers.domain.planted", "rest_framework"),
        ("domain-is-pure", "apps.offers.domain.planted", "celery"),
        ("domain-is-pure", "apps.offers.domain.planted", "httpx"),
        ("domain-is-pure", "core.domain.planted", "django"),
        ("layers", "apps.offers.application.planted", "apps.offers.api.views"),
        ("layers", "apps.offers.models", "apps.offers.application.commands"),
        ("layers", "apps.offers.infrastructure.planted", "apps.offers.api.views"),
        ("layers", "core.domain.planted", "core.api.views"),
        ("core-knows-no-app", "core.planted", "apps.offers.application.commands"),
        (
            "infrastructure-via-container",
            "apps.offers.api.planted",
            "apps.offers.infrastructure.adapter",
        ),
        (
            "infrastructure-via-container",
            "apps.offers.application.planted",
            "apps.cases.infrastructure.adapter",
        ),
    ],
)
def test_planted_violation_breaks_the_contract(
    project: Path, contract: str, module: str, imported: str
) -> None:
    plant(project, module, f"import {imported}\n")

    result = lint_imports(project)

    assert result.returncode != 0
    assert f"{contract} BROKEN" in result.stdout, result.stdout + result.stderr
