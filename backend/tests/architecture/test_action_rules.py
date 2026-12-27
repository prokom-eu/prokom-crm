from pathlib import Path

import pytest

from tests.architecture.action_rules import action_violations

BACKEND = Path(__file__).resolve().parents[2]
COMMANDS = "apps.offers.application.commands"
ACTION = "@command(name='offers.send')\ndef send(ctx): ..."


def plant(backend: Path, module: str, source: str) -> None:
    file = backend.joinpath(*module.split(".")).with_suffix(".py")
    file.parent.mkdir(parents=True)
    file.write_text(source, encoding="utf-8")


def test_every_change_in_the_current_code_is_an_action() -> None:
    assert action_violations(BACKEND) == []


@pytest.mark.parametrize(
    ("module", "source"),
    [
        (COMMANDS, "def send(ctx): ..."),
        (COMMANDS, "async def send(ctx): ..."),
        (COMMANDS, "@transaction.atomic\ndef send(ctx): ..."),
        (COMMANDS, f"{ACTION[:-3]}\n    other(Context(actor=a))"),
        (COMMANDS, f"{ACTION[:-3]}\n    other(Context.for_person(ctx.user))"),
        ("apps.offers.application.sending", ACTION),
        ("apps.offers.services", ACTION.replace("@command", "@actions.command")),
        ("apps.offers.api.views", "from apps.offers.models import Offer"),
        ("apps.offers.api.views", "from ..models import Offer"),
        (COMMANDS, f"{ACTION[:-3]}\n    other(Context.for_reaction(event))"),
        ("apps.offers.application.reactions", "from apps.offers.models import Offer"),
    ],
)
def test_change_past_the_rules_is_a_violation(tmp_path: Path, module: str, source: str) -> None:
    plant(tmp_path, module, source)

    assert len(action_violations(tmp_path)) == 1


@pytest.mark.parametrize(
    ("module", "source"),
    [
        (COMMANDS, f"{ACTION}\ndef _helper(): ..."),
        ("apps.offers.application.queries", "def list_offers(user): ..."),
        ("apps.offers.api.views", "from apps.offers.application import commands"),
        ("apps.offers.api.views", "Context.for_person(user, clock=clock)"),
        ("apps.offers.tests.test_commands", ACTION),
        ("apps.offers.application.reactions", "Context.for_reaction(event, clock=clock)"),
    ],
)
def test_the_right_way_is_allowed(tmp_path: Path, module: str, source: str) -> None:
    plant(tmp_path, module, source)

    assert action_violations(tmp_path) == []
