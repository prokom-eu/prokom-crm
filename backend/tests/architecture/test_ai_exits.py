"""Changing the provider changes only the gateway, and nobody goes to a model around it."""

from pathlib import Path

import pytest

from tests.architecture.ai_exits import ai_exits

BACKEND = Path(__file__).resolve().parents[2]


def plant(backend: Path, module: str, source: str) -> None:
    file = backend.joinpath(*module.split(".")).with_suffix(".py")
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(source, encoding="utf-8")


def test_nobody_talks_to_a_model_around_the_gateway() -> None:
    assert ai_exits(BACKEND) == []


@pytest.mark.parametrize(
    ("module", "source"),
    [
        ("apps.offers.application.commands", "import openai"),
        ("apps.offers.application.commands", "from langchain.agents import Agent"),
        ("core.search.registry", "import anthropic"),
        ("apps.ai_gateway.application.mail", "import anthropic"),
        ("apps.offers.application.commands", "from config import container\ncontainer.ai_model()"),
        ("apps.ai_gateway.application.mail", "ports.Prompt(instruction='')"),
    ],
)
def test_way_around_is_noticed(tmp_path: Path, module: str, source: str) -> None:
    plant(tmp_path, module, source)

    assert len(ai_exits(tmp_path)) == 1


@pytest.mark.parametrize(
    ("module", "source"),
    [
        ("apps.ai_gateway.infrastructure.provider", "import anthropic"),
        ("apps.ai_gateway.application.gateway", "container.ai_model()\nPrompt()"),
        ("apps.offers.application.commands", "import openailike"),
    ],
)
def test_right_way_is_allowed(tmp_path: Path, module: str, source: str) -> None:
    plant(tmp_path, module, source)

    assert ai_exits(tmp_path) == []
