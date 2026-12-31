"""The gateway of AI turned on, with a model that says what the test tells it to say.

Here, and not in the app, because an app does not name its own adapter (docs/03 §9).
"""

from collections.abc import Mapping
from decimal import Decimal

import pytest
from pytest_django.fixtures import Settings

from apps.ai_gateway.application.gateway import ForeignText
from apps.ai_gateway.application.ports import Usage
from apps.ai_gateway.infrastructure.fake_ai import FakeAi
from apps.ai_gateway.permissions import MODULE
from core.dataclass.classes import DataClass
from core.modules.models import ModuleSwitch
from core.modules.tests.builders import turn

__all__ = ["ANSWER", "FAKE", "TEXT", "FakeAi", "answer", "mail", "turn_ai_on"]
FAKE = "apps.ai_gateway.infrastructure.fake_ai.FakeAi"
TEXT = "Dzień dobry, prosimy o wycenę czterech kamer do pensjonatu."
ANSWER: dict[str, str] = {
    "kind": "SALE",
    "line": "BIZNES",
    "customer_name": "Pensjonat Zmyślony",
    "nip": "",
    "need": "Cztery kamery do pensjonatu",
    "due": "",
}


def mail(text: str = TEXT, *, data_class: DataClass = DataClass.PUBLIC) -> ForeignText:
    """Made up, so public. A real one is confidential."""
    return ForeignText(text=text, origin="mail:example", data_class=data_class)


def turn_ai_on(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> type[FakeAi]:
    """Tests with real transactions empty the tables, so call it in every test."""
    settings.AI_MODEL_ADAPTER = FAKE
    monkeypatch.setattr(FakeAi, "sent", [])
    monkeypatch.setattr(FakeAi, "answers", {TEXT: ANSWER})
    monkeypatch.setattr(FakeAi, "worst", Decimal("0.05"))
    monkeypatch.setattr(FakeAi, "usage", Usage(100, 20, Decimal("0.003")))
    if not ModuleSwitch.objects.filter(module=MODULE.code).exists():
        turn(MODULE.code, on=True)
    return FakeAi


def answer(**changed: str) -> Mapping[str, object]:
    return {**ANSWER, **changed}
