"""An app imports from another app only its `application` package (docs/03 §3, rule 2)."""

from pathlib import Path

import pytest

from tests.architecture.app_boundaries import boundary_violations

APPS = Path(__file__).resolve().parents[2] / "apps"


def plant(apps: Path, source: str) -> None:
    file = apps / "offers" / "application" / "commands.py"
    file.parent.mkdir(parents=True)
    file.write_text(source, encoding="utf-8")


def test_current_code_respects_app_boundaries() -> None:
    assert boundary_violations(APPS) == []


@pytest.mark.parametrize(
    "source",
    [
        "import apps.cases.models",
        "from apps.cases.models import Case",
        "from apps.cases import models",
        "from apps.cases.domain.stages import Stage",
        "from apps.cases.infrastructure.repo import Repo",
        "from apps.cases.api import views",
        "from apps import cases",
        "from ...cases.models import Case",
        "def f():\n    from apps.cases.models import Case",
    ],
)
def test_reaching_into_another_app_is_a_violation(tmp_path: Path, source: str) -> None:
    plant(tmp_path, source)

    assert len(boundary_violations(tmp_path)) == 1


@pytest.mark.parametrize(
    "source",
    [
        "from apps.cases.application.queries import get_case",
        "from apps.cases.application import queries",
        "from apps.cases import application",
        "from apps.offers.models import Offer",
        "from ..models import Offer",
        "from core.domain import errors",
        "import django",
    ],
)
def test_public_functions_and_own_code_are_allowed(tmp_path: Path, source: str) -> None:
    plant(tmp_path, source)

    assert boundary_violations(tmp_path) == []
