"""Made-up actions for tests of the mechanism. They write codes: the core has no records yet."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

import pytest

from core.actions.application.command import command
from core.actions.application.context import Context
from core.actions.registry import ActionRegistry
from core.auth.models import RecoveryCode, StaffUser
from core.auth.tests.builders import CLOCK, staff
from core.domain.ids import ObjectRef
from core.events.registry import EventType, event_types
from core.permissions.registry import Permission, registry
from core.permissions.roles import Role

ADDED = EventType("example.code.added", version=1, fields=frozenset({"name"}))
RIGHT = "example.add"
CATALOGUE = ActionRegistry()


@dataclass(frozen=True, slots=True)
class CodeDTO:
    id: UUID
    name: str
    price: Decimal
    added_at: datetime


def write_code(ctx: Context, name: str) -> CodeDTO:
    holder = StaffUser.objects.order_by("id").first()
    assert holder
    code = RecoveryCode.objects.create(user=holder, code_hash=name)
    return CodeDTO(code.pk, name, Decimal("12.50"), ctx.clock.now())


def note(ctx: Context, code: CodeDTO) -> None:
    ctx.record(ADDED.name, subject=ObjectRef("code", code.id), after={"name": code.name})


@command(
    name="example.add",
    description="Dodaje kod",
    permission=RIGHT,
    emits=ADDED.name,
    idempotent=True,
    catalogue=CATALOGUE,
)
def add_code(ctx: Context, *, name: str) -> CodeDTO:
    code = write_code(ctx, name)
    note(ctx, code)
    return code


@command(
    name="example.send",
    description="Wysyła kod do klienta",
    permission=RIGHT,
    emits=ADDED.name,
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
