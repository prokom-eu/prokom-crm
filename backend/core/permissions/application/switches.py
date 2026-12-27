from django.db import transaction

from core.auth.application.security_log import record_security_event
from core.auth.models import StaffUser
from core.domain.clock import Clock
from core.permissions.application.access import require_permission
from core.permissions.models import AccessSwitch
from core.permissions.registry import ACCESS_MANAGE
from core.permissions.switches import Switch

ACCESS_CHANGED = "access.changed"


@transaction.atomic
def change_access(
    user: StaffUser, switch: Switch, *, enabled: bool, actor: StaffUser, clock: Clock
) -> None:
    require_permission(actor, ACCESS_MANAGE)
    # why: the lock puts parallel changes in order, so every trace has the true previous value.
    StaffUser.objects.select_for_update().get(pk=user.pk)
    current = AccessSwitch.objects.filter(user=user, kind=switch.kind, target=switch.target)
    before = current.values_list("enabled", flat=True).first()
    if before == enabled:
        return
    AccessSwitch.objects.update_or_create(
        user=user, kind=switch.kind, target=switch.target, defaults={"enabled": enabled}
    )
    record_security_event(
        ACCESS_CHANGED,
        actor=actor,
        subject=user,
        clock=clock,
        kind=switch.kind,
        target=switch.target,
        before=before,
        after=enabled,
    )
