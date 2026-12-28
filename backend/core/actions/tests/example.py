"""Made-up actions for tests of the mechanism. They write codes: the core has no records yet."""

from collections.abc import Callable
from uuid import UUID

import pytest

from core.actions.application.command import command
from core.actions.application.context import Context
from core.actions.registry import ActionRegistry
from core.auth.models import RecoveryCode, StaffUser
from core.auth.tests.builders import CLOCK, staff
from core.dataclass.classes import DataClass
from core.domain.ids import ObjectRef
from core.events.registry import EventType, event_types
from core.permissions.registry import Permission, registry
from core.permissions.roles import Role

ADDED = EventType(
    "example.code.added",
    version=1,
    fields={"name": DataClass.INTERNAL},
    data_class=DataClass.INTERNAL,
)
RIGHT = "example.add"
CATALOGUE = ActionRegistry()


def write_code(_ctx: Context, name: str) -> RecoveryCode:
    holder = StaffUser.objects.order_by("id").first()
    assert holder
    return RecoveryCode.objects.create(user=holder, code_hash=name)


def note(ctx: Context, code: RecoveryCode) -> None:
    ctx.record(ADDED.name, subject=ObjectRef("code", code.pk), after={"name": code.code_hash})


@command(
    name="example.add",
    description="Dodaje kod",
    permission=RIGHT,
    emits=ADDED.name,
    idempotent=True,
    human_only=False,
    catalogue=CATALOGUE,
)
def add_code(ctx: Context, *, name: str) -> UUID:
    code = write_code(ctx, name)
    note(ctx, code)
    return code.pk


@command(
    name="example.send",
    description="Wysyła kod do klienta",
    permission=RIGHT,
    emits=ADDED.name,
    idempotent=True,
    human_only=True,
    catalogue=CATALOGUE,
)
def send_code(ctx: Context, *, name: str) -> None:
    note(ctx, write_code(ctx, name))


def action(
    work: Callable[[Context], None], *, permission: str = RIGHT
) -> Callable[[Context], None]:
    """An action made on the spot, for one test."""

    def run(ctx: Context) -> None:
        work(ctx)

    return command(
        name="example.on_the_spot",
        description="Na jeden test",
        permission=permission,
        emits=ADDED.name,
        idempotent=False,
        human_only=False,
        catalogue=ActionRegistry(),
    )(run)


def register_example(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(registry, "_permissions", dict(registry._permissions))
    registry.register(Permission(RIGHT, "Przykład", {Role.SALES}))
    event_types.register(ADDED)


def context(user: StaffUser | None = None, *, key: str = "k1") -> Context:
    return Context.for_person(user or staff(), clock=CLOCK, idempotency_key=key)


def codes() -> list[str]:
    return list(RecoveryCode.objects.order_by("id").values_list("code_hash", flat=True))
