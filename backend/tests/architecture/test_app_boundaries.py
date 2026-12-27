"""An app imports from another app only its `application` package (docs/03 §3, rule 2)."""

from pathlib import Path

import pytest

from tests.architecture.app_boundaries import adapter_violations, boundary_violations

BACKEND = Path(__file__).resolve().parents[2]


def plant(backend: Path, source: str, module: str = "apps.offers.application.commands") -> None:
    file = backend.joinpath(*module.split(".")).with_suffix(".py")
    file.parent.mkdir(parents=True)
    file.write_text(source, encoding="utf-8")


def test_current_code_respects_the_boundaries() -> None:
    # why: a moved directory would give an empty list of files and a test that always passes.
    assert all((BACKEND / package).is_dir() for package in ("core", "apps", "config"))
    assert boundary_violations(BACKEND) == []
    assert adapter_violations(BACKEND) == []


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


@pytest.mark.parametrize(
    ("module", "source"),
    [
        ("apps.offers.services", "import apps.offers.infrastructure.adapter"),
        ("apps.offers.signals", "from apps.offers.infrastructure import adapter"),
        ("apps.offers.apps", "from .infrastructure.adapter import Adapter"),
        ("apps.offers.application.commands", "import apps.offers.infrastructure.adapter"),
        ("config.celery", "import apps.offers.infrastructure.adapter"),
        ("core.registry", "from apps.offers.infrastructure import adapter"),
        ("apps.offers.models", "import config.container"),
        ("apps.offers.models", "from config import container"),
        ("apps.offers.models", "from config.container import mailer"),
        ("apps.offers.api.views", "import config.container"),
        ("core.api.views", "import config.container"),
        ("core.auth.api.views", "import config.container"),
        ("core.auth.models", "import config.container"),
        ("core.auth.application.login", "import core.auth.infrastructure.adapter"),
        ("apps.offers.application.commands", "import core.auth.infrastructure.adapter"),
    ],
)
def test_reaching_for_an_adapter_is_a_violation(tmp_path: Path, module: str, source: str) -> None:
    plant(tmp_path, source, module)

    assert len(adapter_violations(tmp_path)) == 1


@pytest.mark.parametrize(
    ("module", "source"),
    [
        ("config.container", "import apps.offers.infrastructure.adapter"),
        ("apps.offers.infrastructure.adapter", "from .client import Client"),
        ("apps.offers.application.commands", "import config.container"),
        ("core.application.commands", "from config import container"),
        ("core.auth.application.passwords", "from config import container"),
        ("config.container", "import core.auth.infrastructure.adapter"),
        ("core.auth.infrastructure.adapter", "from .client import Client"),
    ],
)
def test_the_right_way_to_an_adapter_is_allowed(tmp_path: Path, module: str, source: str) -> None:
    plant(tmp_path, source, module)

    assert adapter_violations(tmp_path) == []
