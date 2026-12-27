"""Ways around the rules of actions (docs/05 §4): machines, borrowed rights, foreign records."""

from uuid import UUID

import pytest

from core.actions.application.context import Context, HumanOnlyError
from core.actions.tests.example import (
    RIGHT,
    action,
    add_code,
    codes,
    context,
    note,
    register_example,
    send_code,
    write_code,
)
from core.auth.models import RecoveryCode, StaffUser
from core.auth.tests.builders import CLOCK, staff
from core.domain.ids import new_id
from core.events.domain.actor import Actor, ActorKind, InvalidActorError
from core.events.models import Event
from core.permissions.application.access import AccessDeniedError
from core.permissions.application.records import (
    MissingRecordRuleError,
    RecordDeniedError,
    record_rules,
)
from core.permissions.registry import Permission, UnknownPermissionError, registry
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def example(monkeypatch: pytest.MonkeyPatch) -> None:
    register_example(monkeypatch)


def agent_of(person: StaffUser) -> Context:
    actor = Actor.agent(new_id(), on_behalf_of=person.pk)
    return Context(actor=actor, user=person, clock=CLOCK, idempotency_key="k1")


def automation(*granted: str) -> Context:
    actor = Actor.automated("example.nightly")
    return Context(actor=actor, granted=frozenset(granted), clock=CLOCK, idempotency_key="k1")


def machines() -> list[Context]:
    return [agent_of(staff(role=Role.OWNER)), automation(RIGHT)]


@pytest.mark.parametrize("machine", [0, 1], ids=["agent of the owner", "automation"])
def test_machine_cannot_run_an_action_reserved_for_people(machine: int) -> None:
    ctx = machines()[machine]

    with pytest.raises(HumanOnlyError):
        send_code(ctx, name="a")

    assert (codes(), Event.objects.count()) == ([], 0)


@pytest.mark.parametrize("machine", [0, 1], ids=["agent of the owner", "automation"])
def test_machine_cannot_reach_it_through_another_action(machine: int) -> None:
    def work(ctx: Context) -> None:
        note(ctx, write_code(ctx, "outer"))
        send_code(ctx, name="a")

    ctx = machines()[machine]
    with pytest.raises(HumanOnlyError):
        action(work)(ctx)

    assert (codes(), Event.objects.count()) == ([], 0)


def test_person_can_run_the_action_that_machines_cannot() -> None:
    send_code(context(), name="a")

    assert codes() == ["a"]


def test_agent_has_no_more_rights_than_its_person() -> None:
    with pytest.raises(AccessDeniedError):
        add_code(agent_of(staff(role=Role.SHOP)), name="a")


def test_automation_has_only_the_rights_it_was_given() -> None:
    staff()

    with pytest.raises(AccessDeniedError):
        add_code(automation("access.manage"), name="a")


def test_nested_action_asks_for_its_own_right() -> None:
    registry.register(Permission("example.other", "Inne", {Role.SHOP}))

    def work(ctx: Context) -> None:
        note(ctx, write_code(ctx, "outer"))
        add_code(ctx, name="a")

    with pytest.raises(AccessDeniedError):
        action(work, permission="example.other")(context(staff(role=Role.SHOP)))

    assert codes() == []


@pytest.mark.parametrize(
    "change", [{"is_active": False}, {"role": Role.SHOP}, {"session_version": 1}]
)
def test_right_lost_a_moment_ago_counts(change: dict[str, object]) -> None:
    ctx = context()
    StaffUser.objects.update(**change)

    with pytest.raises(AccessDeniedError):
        add_code(ctx, name="a")


def test_mistyped_permission_lets_nobody_in() -> None:
    for ctx in (context(staff(role=Role.OWNER)), automation("example.ad")):
        with pytest.raises(UnknownPermissionError):
            action(lambda _: None, permission="example.ad")(ctx)


def test_foreign_record_is_refused_also_with_a_known_identifier(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        record_rules, "_rules", {RecoveryCode: lambda user, records: records.filter(user=user)}
    )
    foreign = RecoveryCode.objects.create(user=staff("ola@example.test"), code_hash="ola")

    def work(ctx: Context) -> None:
        ctx.require_object(foreign)
        note(ctx, write_code(ctx, "a"))

    with pytest.raises(RecordDeniedError):
        action(work)(context())

    assert codes() == ["ola"]


def test_action_sees_the_person_as_they_are_now() -> None:
    registry.register(Permission("example.shop", "Sklep", {Role.SALES, Role.SHOP}))
    seen: list[str] = []

    def work(ctx: Context) -> None:
        assert ctx.user
        seen.append(ctx.user.role)
        note(ctx, write_code(ctx, "a"))

    ctx = context()
    StaffUser.objects.update(role=Role.SHOP)
    action(work, permission="example.shop")(ctx)

    assert seen == [Role.SHOP]


def test_automation_has_to_name_a_record_that_exists_and_has_a_rule(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    code = RecoveryCode.objects.create(user=staff(), code_hash="a")

    with pytest.raises(MissingRecordRuleError):
        automation(RIGHT).require_object(code)
    monkeypatch.setattr(record_rules, "_rules", {RecoveryCode: lambda _, records: records})
    automation(RIGHT).require_object(code)
    with pytest.raises(RecordDeniedError):
        automation(RIGHT).require_object(RecoveryCode(user=code.user))


SELLER, OWNER = new_id(), new_id()


@pytest.mark.parametrize(
    ("actor", "person", "granted"),
    [
        (Actor.person(SELLER), OWNER, frozenset()),
        (Actor.person(SELLER), None, frozenset()),
        (Actor.agent(new_id(), on_behalf_of=SELLER), OWNER, frozenset()),
        (Actor.automated("example.nightly"), OWNER, frozenset()),
        (Actor.person(SELLER), SELLER, frozenset({RIGHT})),
        (Actor(ActorKind.CUSTOMER, SELLER), None, frozenset()),
        (Actor(ActorKind.ANONYMOUS), None, frozenset()),
    ],
)
def test_context_cannot_borrow_the_rights_of_somebody_else(
    actor: Actor, person: UUID | None, granted: frozenset[str]
) -> None:
    user = StaffUser(pk=person) if person else None

    with pytest.raises(InvalidActorError):
        Context(actor=actor, user=user, granted=granted, clock=CLOCK)
