from uuid import UUID

from core.actions.application.command import command
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.domain.errors import DomainError
from core.domain.ids import ObjectRef
from core.modules.application.events import MODULE_SWITCHED
from core.modules.models import ModuleSwitch
from core.modules.permissions import MODULES_MANAGE
from core.modules.registry import modules


class NoSuchPersonError(DomainError, code="no_such_person"):
    pass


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
    """None removes the switch: the company, or the author of the module, decides again."""
    code = modules.get(module).code
    if person_id and not StaffUser.objects.filter(pk=person_id).exists():
        raise NoSuchPersonError
    current = (
        ModuleSwitch.objects.select_for_update().filter(module=code, user_id=person_id).first()
    )
    before = current.enabled if current else None
    switch = current or ModuleSwitch(module=code, user_id=person_id)
    # why: Django forgets the identifier of a removed record, and the event names it.
    switch_id = switch.pk
    if enabled is None:
        if current:
            current.delete()
    else:
        switch.enabled = enabled
        switch.changed_by_id = ctx.require_person().pk
        switch.changed_at = ctx.clock.now()
        switch.save()
    ctx.record(
        MODULE_SWITCHED.name,
        subject=ObjectRef("module_switch", switch_id),
        before={"enabled": before},
        after={"enabled": enabled},
        data={"module": code, "person": person_id},
    )
