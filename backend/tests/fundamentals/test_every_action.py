"""Fundaments 1, 3 and 7 (docs/05 §10), checked on every action of the system.

A new action without an example here stops CI. The core has none of its own yet, so for now a
made-up action shows that the checks work.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass

import pytest

from core.actions.application.context import Context
from core.actions.registry import Action, registry
from core.actions.tests.example import CATALOGUE, codes, register_example
from core.auth.tests.builders import CLOCK, staff
from core.events.models import Event
from core.events.registry import event_types
from core.permissions.application.access import AccessDeniedError
from core.permissions.registry import registry as permissions
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


@dataclass(frozen=True)
class Example:
    """Input of an action and the number of records it may add."""

    inputs: Callable[[], dict[str, object]]
    records: Callable[[], int]


EXAMPLES = {
    "example.add": Example(lambda: {"name": "a"}, lambda: len(codes())),
    "example.send": Example(lambda: {"name": "a"}, lambda: len(codes())),
}
ACTIONS = [*registry, *CATALOGUE]


@pytest.fixture(autouse=True)
def example(monkeypatch: pytest.MonkeyPatch) -> None:
    register_example(monkeypatch)


def without_example(actions: Iterable[Action]) -> set[str]:
    return {action.info.name for action in actions} - EXAMPLES.keys()


def run(action: Action, role: Role) -> None:
    ctx = Context.for_person(staff(role=role), clock=CLOCK, idempotency_key="k1")
    action(ctx, **EXAMPLES[action.info.name].inputs())


def test_every_action_has_an_example() -> None:
    assert ACTIONS
    assert without_example(ACTIONS) == set()


def test_missing_example_is_noticed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delitem(EXAMPLES, "example.add")

    assert without_example(ACTIONS) == {"example.add"}


@pytest.mark.parametrize("action", ACTIONS, ids=lambda action: action.info.name)
def test_every_action_is_declared_with_a_known_right_and_event(action: Action) -> None:
    assert permissions.get(action.info.permission)
    assert event_types.get(action.info.emits)


@pytest.mark.parametrize("action", ACTIONS, ids=lambda action: action.info.name)
def test_every_action_records_its_event(action: Action) -> None:
    run(action, Role.OWNER)

    event = Event.objects.get(type=action.info.emits)
    assert (event.actor_kind, event.occurred_at) == ("human", CLOCK.now())


@pytest.mark.parametrize("action", ACTIONS, ids=lambda action: action.info.name)
def test_every_action_refuses_without_the_right(action: Action) -> None:
    outsider = next(
        role for role in reversed(Role) if role not in permissions.get(action.info.permission).roles
    )
    assert outsider is not Role.OWNER

    with pytest.raises(AccessDeniedError):
        run(action, outsider)

    assert (EXAMPLES[action.info.name].records(), Event.objects.count()) == (0, 0)


@pytest.mark.parametrize(
    "action",
    [action for action in ACTIONS if action.info.idempotent],
    ids=lambda action: action.info.name,
)
def test_every_idempotent_action_acts_once_for_one_key(action: Action) -> None:
    example = EXAMPLES[action.info.name]
    ctx = Context.for_person(staff(role=Role.OWNER), clock=CLOCK, idempotency_key="k1")
    inputs = example.inputs()

    first, second = action(ctx, **inputs), action(ctx, **inputs)

    assert first == second
    assert (example.records(), Event.objects.count()) == (1, 1)
