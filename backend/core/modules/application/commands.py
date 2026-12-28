from uuid import UUID

from django.db.models import QuerySet

from core.actions.application.command import command
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.domain.errors import DomainError
from core.domain.ids import ObjectRef
from core.locks import lock_name
from core.modules.application.events import MODULE_SWITCHED
from core.modules.models import ModuleSwitch
from core.modules.permissions import MODULES_MANAGE
from core.modules.registry import modules


class NoSuchPersonError(DomainError, code="no_such_person"):
    pass


class NoSuchSwitchError(DomainError, code="no_such_switch"):
    """There is nothing to remove, so nothing would change."""


class ModuleAlwaysOnError(DomainError, code="module_always_on"):
    """The company cannot work without this module."""


@command(
    name="modules.switch",
    description="Włącza albo wyłącza moduł dla firmy lub jednej osoby",
    permission=MODULES_MANAGE,
    emits=MODULE_SWITCHED.name,
    idempotent=False,
    human_only=True,
)
def switch_module(
    ctx: Context, *, module: str, enabled: bool | None, person_id: UUID | None = None
) -> None:
    """None removes the switch: the company, or the author of the module, decides again.

    Turning a module off for the company turns it off for everybody, also for people who had it
    turned on for themselves: this is how the owner stops a module after an incident.
    """
    found = modules.get(module)
    if enabled is False and not found.can_be_off:
        raise ModuleAlwaysOnError
    if person_id and not StaffUser.objects.filter(pk=person_id).exists():
        raise NoSuchPersonError
    # why: two first switches at once have no common row to wait for.
    lock_name(f"module:{found.code}")
    switches = ModuleSwitch.objects.filter(module=found.code)
    current = switches.filter(user_id=person_id).first()
    before = current.enabled if current else None
    also_off_for = _remove_own(switches) if enabled is False and not person_id else []
    ctx.record(
        MODULE_SWITCHED.name,
        subject=ObjectRef("module_switch", _store(ctx, found.code, current, person_id, enabled)),
        before={"enabled": before},
        after={"enabled": enabled},
        data={"module": found.code, "person": person_id, "also_off_for": also_off_for},
    )


def _remove_own(switches: QuerySet[ModuleSwitch]) -> list[UUID]:
    own = switches.filter(user__isnull=False, enabled=True).order_by("user_id")
    people = [switch.user_id for switch in own if switch.user_id]
    own.delete()
    return people


def _store(
    ctx: Context,
    module: str,
    current: ModuleSwitch | None,
    person_id: UUID | None,
    enabled: bool | None,
) -> UUID:
    if enabled is not None:
        switch = current or ModuleSwitch(module=module, user_id=person_id)
        switch.enabled = enabled
        switch.changed_by = ctx.require_person()
        switch.changed_at = ctx.clock.now()
        switch.save()
        return switch.pk
    if current is None:
        raise NoSuchSwitchError
    # why: Django forgets the identifier of a removed record, and the event names it.
    removed = current.pk
    current.delete()
    return removed
