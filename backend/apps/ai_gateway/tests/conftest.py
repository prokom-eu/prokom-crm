import pytest
from pytest_django.fixtures import Settings

from tests.ai import FakeAi, turn_ai_on


@pytest.fixture
def fake_ai(
    db: None,  # noqa: ARG001 why: the switch of the module is a row
    monkeypatch: pytest.MonkeyPatch,
    settings: Settings,
) -> type[FakeAi]:
    return turn_ai_on(monkeypatch, settings)
