import pytest

from core.modules.tests.builders import register_examples


@pytest.fixture(autouse=True)
def example_modules(monkeypatch: pytest.MonkeyPatch) -> None:
    register_examples(monkeypatch)
