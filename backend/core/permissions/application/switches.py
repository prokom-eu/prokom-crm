from django.db import transaction

from core.auth.application.locking import lock_actor_and_subject
from core.auth.application.security_log import record_security_event
from core.auth.models import StaffUser
from core.domain.clock import Clock
from core.events.registry import EventType
from core.permissions.application.access import require_permission
from core.permissions.models import AccessSwitch
from core.permissions.registry import ACCESS_MANAGE
from core.permissions.switches import Switch

ACCESS_CHANGED = EventType("access.changed", version=1, fields={"kind", "target", "enabled"})


@transaction.atomic
def change_access(
    user: StaffUser, switch: Switch, *, enabled: bool | None, actor: StaffUser, clock: Clock
) -> None:
    """None removes the switch: the role of this person decides again."""
    actor, user = lock_actor_and_subject(actor, user)
    require_permission(actor, ACCESS_MANAGE)
    current = AccessSwitch.objects.filter(user=user, kind=switch.kind, target=switch.target)
    before = current.values_list("enabled", flat=True).first()
    if before == enabled:
        return
    _store(user, switch, enabled=enabled)
    record_security_event(
        ACCESS_CHANGED.name,
        actor=actor,
        subject=user,
        clock=clock,
        kind=switch.kind,
        target=switch.target,
        before={"enabled": before},
        after={"enabled": enabled},
    )


def _store(user: StaffUser, switch: Switch, *, enabled: bool | None) -> None:
    if enabled is None:
        AccessSwitch.objects.filter(user=user, kind=switch.kind, target=switch.target).delete()
        return
    AccessSwitch.objects.update_or_create(
        user=user, kind=switch.kind, target=switch.target, defaults={"enabled": enabled}
    )
