from django.db import transaction

from core.auth.application.security_log import record_security_event
from core.auth.models import RecoveryCode, StaffUser, TotpDevice
from core.domain.clock import Clock
from core.domain.errors import DomainError
from core.permissions.application.access import require_permission
from core.permissions.registry import ACCESS_MANAGE
from core.permissions.roles import Role

ACCOUNT_DISABLED = "account.disabled"
SECOND_FACTOR_RESET = "second_factor.reset"


class LastOwnerError(DomainError, code="last_owner"):
    """Without an active owner nobody could manage accounts."""


@transaction.atomic
def disable_account(user: StaffUser, *, actor: StaffUser, clock: Clock) -> None:
    """Ends every session of this person; enabling the account later does not bring them back."""
    require_permission(actor, ACCESS_MANAGE)
    # why: owners are locked together, so two of them cannot disable each other at the same time.
    owners = StaffUser.objects.select_for_update().filter(role=Role.OWNER, is_active=True)
    if {owner.pk for owner in owners.order_by("pk")} == {user.pk}:
        raise LastOwnerError
    locked = StaffUser.objects.select_for_update().get(pk=user.pk)
    locked.is_active = False
    locked.session_version += 1
    locked.save(update_fields=["is_active", "session_version"])
    record_security_event(ACCOUNT_DISABLED, actor=actor, subject=user, clock=clock)


@transaction.atomic
def reset_second_factor(user: StaffUser, *, actor: StaffUser, clock: Clock) -> None:
    """For a lost or replaced phone: the next login enrolls a new device."""
    if actor != user:
        require_permission(actor, ACCESS_MANAGE)
    locked = StaffUser.objects.select_for_update().get(pk=user.pk)
    TotpDevice.objects.filter(user=user).delete()
    RecoveryCode.objects.filter(user=user).delete()
    locked.session_version += 1
    locked.save(update_fields=["session_version"])
    record_security_event(SECOND_FACTOR_RESET, actor=actor, subject=user, clock=clock)
