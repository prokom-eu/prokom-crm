"""KA3: the same key gives the first result and changes nothing (docs/05 §4)."""

import pytest

from core.actions.application.command import InvalidResultError, UnprotectedActionError, command
from core.actions.application.context import Context
from core.actions.application.idempotency import (
    ActionInsideItselfError,
    KeyReusedError,
    MissingKeyError,
)
from core.actions.models import IdempotencyRecord
from core.actions.registry import ActionRegistry
from core.actions.tests.example import (
    ADDED,
    RIGHT,
    action,
    add_code,
    codes,
    context,
    note,
    write_code,
)
from core.auth.models import RecoveryCode, StaffUser
from core.auth.tests.builders import CLOCK, staff
from core.domain.ids import new_id
from core.events.domain.actor import Actor
from core.events.models import Event
from core.permissions.application.access import AccessDeniedError
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


def test_second_call_gives_the_first_result_and_does_nothing() -> None:
    user = staff()

    first = add_code(context(user), name="a")
    second = add_code(context(user), name="a")

    assert second == first
    assert RecoveryCode.objects.get().pk == second
    assert (codes(), Event.objects.count()) == (["a"], 1)


def test_other_key_is_another_call() -> None:
    user = staff()

    add_code(context(user, key="k1"), name="a")
    add_code(context(user, key="k2"), name="a")

    assert codes() == ["a", "a"]


def test_same_key_in_another_action_is_another_call() -> None:
    @command(
        name="example.add_other",
        description="Inna czynność",
        permission=RIGHT,
        emits=ADDED.name,
        idempotent=True,
        human_only=False,
        catalogue=ActionRegistry(),
    )
    def add_other(ctx: Context, *, name: str) -> None:
        note(ctx, write_code(ctx, f"other {name}"))

    user = staff()
    add_code(context(user), name="a")
    add_other(context(user), name="a")

    assert codes() == ["a", "other a"]


def test_same_key_with_other_data_is_refused() -> None:
    user = staff()
    add_code(context(user), name="a")

    with pytest.raises(KeyReusedError):
        add_code(context(user), name="b")

    assert codes() == ["a"]


def agent(agent_id: object, person: StaffUser) -> Context:
    actor = Actor.agent(agent_id, on_behalf_of=person.pk)  # type: ignore[arg-type]  # why: UUID from the test
    return Context(actor=actor, user=person, clock=CLOCK, idempotency_key="k1")


def test_key_of_somebody_else_never_gives_their_result() -> None:
    anna, ola, machine = staff(), staff("ola@example.test"), new_id()

    results = {
        add_code(ctx, name="a")
        for ctx in (context(anna), context(ola), agent(machine, anna), agent(machine, ola))
    }

    assert len(results) == 4


def test_automation_is_protected_too() -> None:
    staff()
    ctx = Context(
        actor=Actor.automated("example.nightly"),
        granted=frozenset({RIGHT}),
        clock=CLOCK,
        idempotency_key="k1",
    )

    assert add_code(ctx, name="a") == add_code(ctx, name="a")
    assert codes() == ["a"]


def test_result_is_not_given_after_the_right_is_lost() -> None:
    user = staff()
    add_code(context(user), name="a")
    StaffUser.objects.filter(pk=user.pk).update(role=Role.SHOP)

    with pytest.raises(AccessDeniedError):
        add_code(context(user), name="a")


def test_failed_call_does_not_use_up_the_key() -> None:
    fail = True

    @command(
        name="example.unlucky",
        description="Raz się nie udaje",
        permission=RIGHT,
        emits=ADDED.name,
        idempotent=True,
        human_only=False,
        catalogue=ActionRegistry(),
    )
    def unlucky(ctx: Context) -> None:
        note(ctx, write_code(ctx, "a"))
        if fail:
            raise LookupError

    user = staff()
    with pytest.raises(LookupError):
        unlucky(context(user))
    fail = False
    unlucky(context(user))

    assert codes() == ["a"]


@pytest.mark.parametrize("key", ["", "x" * 101, "a\nb"])
def test_missing_or_malformed_key_is_refused(key: str) -> None:
    with pytest.raises(MissingKeyError):
        add_code(context(key=key), name="a")

    assert codes() == []


def test_nested_calls_are_covered_by_the_key_of_the_outer_action() -> None:
    @command(
        name="example.add_two",
        description="Dodaje dwa kody",
        permission=RIGHT,
        emits=ADDED.name,
        idempotent=True,
        human_only=False,
        catalogue=ActionRegistry(),
    )
    def add_two(ctx: Context) -> None:
        note(ctx, write_code(ctx, "outer"))
        add_code(ctx, name="a")
        add_code(ctx, name="b")

    user = staff()
    add_two(context(user))
    add_two(context(user))

    assert codes() == ["outer", "a", "b"]


def test_idempotent_action_inside_an_unprotected_one_is_refused() -> None:
    def work(ctx: Context) -> None:
        note(ctx, write_code(ctx, "outer"))
        add_code(ctx, name="a")

    with pytest.raises(UnprotectedActionError):
        action(work)(context())

    assert codes() == []


def test_stored_record_holds_a_digest_instead_of_the_input() -> None:
    add_code(context(), name="Nowak")

    record = IdempotencyRecord.objects.get()

    assert len(record.input_digest) == 64
    assert record.created_at == CLOCK.now()


def test_action_with_a_key_gives_back_nothing_but_an_identifier() -> None:
    def read_price(_ctx: Context) -> str:
        return "cena zakupu"

    with pytest.raises(InvalidResultError):
        command(
            name="example.price",
            description="Oddaje dane rekordu",
            permission=RIGHT,
            emits=ADDED.name,
            idempotent=True,
            human_only=False,
            catalogue=ActionRegistry(),
        )(read_price)


def test_action_that_calls_itself_with_its_own_key_is_refused() -> None:
    def again(ctx: Context) -> None:
        note(ctx, write_code(ctx, "a"))
        loop(context(StaffUser.objects.get()))

    loop = command(
        name="example.loop",
        description="Woła samą siebie",
        permission=RIGHT,
        emits=ADDED.name,
        idempotent=True,
        human_only=False,
        catalogue=ActionRegistry(),
    )(again)

    with pytest.raises(ActionInsideItselfError):
        loop(context())
