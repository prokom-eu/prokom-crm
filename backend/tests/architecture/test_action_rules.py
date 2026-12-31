from pathlib import Path

import pytest

from tests.architecture.action_rules import action_violations

BACKEND = Path(__file__).resolve().parents[2]
COMMANDS = "apps.offers.application.commands"
ACTION = "@command(name='offers.send')\ndef send(ctx): ..."
REACTIONS = "apps.offers.application.reactions"
REACTION = "@subscriber('offers.follow', events=E)\ndef follow(event, clock): ..."
FOR_SERVICE = "Context.for_service('x.y', granted=R, clock=clock)"
FOR_SCHEDULE = "Context.for_schedule('x.y', granted=R, clock=clock)"
FOR_PERSON = "Context.for_person(user, clock=clock)"
USES_PRACTICE = "from apps.today.practice.filling import fill"
FOR_REACTION = "Context.for_reaction(event, granted={'offers.send'}, clock=clock)"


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
        ("apps.offers.api.views", FOR_REACTION),
        ("apps.offers.tasks", FOR_REACTION),
        ("apps.offers.infrastructure.mail", FOR_REACTION),
        ("apps.offers.application.reactions.sent", FOR_REACTION),
        ("apps.offers.api.views", "Context(actor=Actor.automated('offers.x'), granted=R)"),
        ("apps.offers.tasks", "Context.for_person(user, clock=clock)"),
        ("apps.offers.api.views", FOR_SERVICE),
        ("apps.offers.tasks", FOR_SERVICE),
        ("apps.offers.application.receiving", FOR_SERVICE),
        ("apps.offers.api.views", FOR_SCHEDULE),
        ("apps.offers.api.machine_views", FOR_SCHEDULE),
        ("apps.offers.application.receiving", FOR_SCHEDULE),
        ("apps.offers.api.views", f"make = {FOR_SCHEDULE.split('(', maxsplit=1)[0]}"),
        ("apps.offers.api.views", "partial(Context.for_service, 'x.y')"),
        ("apps.offers.api.views", "from apps.offers.tasks import context"),
        ("apps.offers.tasks", "from apps.offers.models import Offer"),
        ("apps.offers.tasks", "from core.auth.models import StaffUser"),
        ("apps.offers.api.machine_views", "Context.for_person(user, clock=clock)"),
        ("apps.offers.application.handlers", REACTION),
        ("apps.offers.application.reactions.sent", REACTION),
        (REACTIONS, "from apps.offers.models import Offer"),
        (REACTIONS, "from .. import models"),
        (REACTIONS, "from core.auth.models import StaffUser"),
        # The practice day is one file of one app, and it acts only as a person.
        ("apps.offers.practice.filling", FOR_PERSON),
        ("apps.today.practice.cases", FOR_PERSON),
        ("apps.today.management.commands.seed_day", FOR_PERSON),
        ("apps.today.practice.filling", FOR_SERVICE),
        ("apps.today.practice.filling", FOR_SCHEDULE),
        ("apps.today.practice.filling", "Context(actor=Actor.automated('offers.x'), granted=R)"),
        ("apps.today.application.queries", USES_PRACTICE),
        ("apps.today.api.views", USES_PRACTICE),
        ("apps.offers.tasks", USES_PRACTICE),
        ("core.auth.management.commands.seed_demo", USES_PRACTICE),
        ("apps.today.api.views", "from apps.today.management.commands.seed_day import fill"),
        ("apps.today.api.views", "from apps.today.management.commands import seed_day"),
        ("apps.today.api.views", "from apps.today.tests.practice import seed"),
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
        ("apps.offers.api.machine_views", FOR_SERVICE),
        ("apps.offers.tasks", FOR_SCHEDULE),
        (REACTIONS, f"{REACTION}\n{FOR_REACTION}"),
        ("apps.today.practice.filling", FOR_PERSON),
        ("apps.today.management.commands.seed_day", USES_PRACTICE),
    ],
)
def test_the_right_way_is_allowed(tmp_path: Path, module: str, source: str) -> None:
    plant(tmp_path, module, source)

    assert action_violations(tmp_path) == []
