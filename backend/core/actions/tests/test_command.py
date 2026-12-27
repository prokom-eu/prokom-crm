from collections.abc import Callable

import pytest
from django.db import transaction

from core.actions.application.command import MissingEventError, command
from core.actions.application.context import Context, OutsideActionError, UndeclaredEventError
from core.actions.registry import (
    ActionInfo,
    ActionRegistry,
    DuplicateActionError,
    InvalidActionError,
    UnknownActionError,
)
from core.actions.tests.example import (
    ADDED,
    CATALOGUE,
    RIGHT,
    action,
    add_code,
    codes,
    context,
    note,
    write_code,
)
from core.auth.tests.builders import CLOCK, staff
from core.domain.ids import ObjectRef, new_id
from core.events.models import Event

pytestmark = pytest.mark.django_db


def test_action_saves_the_change_and_its_trace_together() -> None:
    user = staff()

    added = add_code(context(user), name="a")

    event = Event.objects.get()
    assert codes() == ["a"]
    assert (event.type, event.actor_kind, event.actor_id) == (ADDED.name, "human", user.pk)
    assert (event.subject_id, event.occurred_at) == (added, CLOCK.now())


def silent(ctx: Context) -> None:
    write_code(ctx, "a")


def traceless_after_savepoint(ctx: Context) -> None:
    code = write_code(ctx, "a")
    with transaction.atomic():
        note(ctx, code)
        transaction.set_rollback(True)


def half_traceless(ctx: Context) -> None:
    note(ctx, write_code(ctx, "traced"))
    traceless_after_savepoint(ctx)


@pytest.mark.parametrize("work", [silent, traceless_after_savepoint, half_traceless])
def test_action_without_its_declared_event_changes_nothing(
    work: Callable[[Context], None],
) -> None:
    with pytest.raises(MissingEventError):
        action(work)(context())

    assert codes() == []


def test_event_that_was_not_declared_undoes_the_action() -> None:
    def work(ctx: Context) -> None:
        note(ctx, write_code(ctx, "a"))
        ctx.record("example.thing.changed", subject=ObjectRef("thing", new_id()))

    with pytest.raises(UndeclaredEventError):
        action(work)(context())

    assert (codes(), Event.objects.count()) == ([], 0)


def test_error_after_the_event_leaves_no_trace() -> None:
    def work(ctx: Context) -> None:
        note(ctx, write_code(ctx, "a"))
        raise LookupError

    with pytest.raises(LookupError):
        action(work)(context())

    assert (codes(), Event.objects.count()) == ([], 0)


def test_event_cannot_be_recorded_before_or_after_the_action() -> None:
    kept: list[Context] = []

    def work(ctx: Context) -> None:
        kept.append(ctx)
        note(ctx, write_code(ctx, "a"))

    action(work)(context())

    for ctx in (kept[0], context(staff("ola@example.test"))):
        with pytest.raises(OutsideActionError):
            ctx.record(ADDED.name, subject=ObjectRef("code", new_id()))
    assert Event.objects.count() == 1


def test_context_kept_after_the_action_cannot_run_another_one() -> None:
    kept: list[Context] = []

    @command(
        name="example.keep",
        description="Zatrzymuje kontekst",
        permission=RIGHT,
        emits=ADDED.name,
        idempotent=True,
        human_only=False,
        catalogue=ActionRegistry(),
    )
    def keep(ctx: Context) -> None:
        kept.append(ctx)
        note(ctx, write_code(ctx, "a"))

    keep(context())

    with pytest.raises(OutsideActionError):
        add_code(kept[0], name="after")
    assert codes() == ["a"]


def test_events_of_one_call_share_a_number_that_the_next_call_does_not() -> None:
    def work(ctx: Context) -> None:
        note(ctx, write_code(ctx, "a"))
        note(ctx, write_code(ctx, "b"))
        action(lambda inner: note(inner, write_code(inner, "c")))(ctx)

    user = staff()
    action(work)(context(user))
    action(work)(context(user))

    numbers = list(Event.objects.order_by("id").values_list("correlation_id", flat=True))
    assert len(set(numbers[:3])) == len(set(numbers[3:])) == 1
    assert numbers[0] != numbers[3]


def test_event_of_a_nested_action_does_not_count_for_the_outer_one() -> None:
    def work(ctx: Context) -> None:
        write_code(ctx, "outer")
        action(lambda inner: note(inner, write_code(inner, "inner")))(ctx)

    with pytest.raises(MissingEventError):
        action(work)(context())

    assert (codes(), Event.objects.count()) == ([], 0)


def test_caught_failure_of_a_nested_action_leaves_only_the_outer_change() -> None:
    def work(ctx: Context) -> None:
        with pytest.raises(MissingEventError):
            action(silent)(ctx)
        note(ctx, write_code(ctx, "outer"))

    action(work)(context())

    assert (codes(), Event.objects.count()) == (["outer"], 1)


@pytest.mark.parametrize("mistake", [{"name": "add"}, {"description": ""}, {"emits": ""}])
def test_incomplete_declaration_is_refused(mistake: dict[str, str]) -> None:
    declaration = {"name": "example.x", "description": "x", "permission": RIGHT, "emits": "x"}

    with pytest.raises(InvalidActionError):
        ActionInfo(**(declaration | mistake), idempotent=False, human_only=False)


@pytest.mark.parametrize("left_out", ["idempotent", "human_only"])
def test_declaration_has_to_decide_about_repetition_and_machines(left_out: str) -> None:
    decisions = {"idempotent": False, "human_only": False}
    del decisions[left_out]

    with pytest.raises(TypeError, match=left_out):
        command(
            name="example.x",
            description="x",
            permission=RIGHT,
            emits="x",
            catalogue=ActionRegistry(),
            **decisions,
        )


def test_second_action_of_the_same_name_is_refused() -> None:
    with pytest.raises(DuplicateActionError):
        CATALOGUE.register(add_code)


def test_registry_finds_an_action_by_its_name() -> None:
    assert CATALOGUE.get("example.add") is add_code
    with pytest.raises(UnknownActionError):
        CATALOGUE.get("example.unknown")


def test_values_are_named_so_that_the_key_covers_all_of_them() -> None:
    with pytest.raises(TypeError, match="named"):
        add_code(context(), "a")  # type: ignore[call-arg]  # why: the mistake under test
