import pytest

from core.actions.tests.example import register_example


@pytest.fixture(autouse=True)
def example(monkeypatch: pytest.MonkeyPatch) -> None:
    register_example(monkeypatch)
