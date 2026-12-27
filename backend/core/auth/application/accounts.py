from django.db import transaction

from core.auth.application.locking import lock_actor_and_subject
from core.auth.application.security_log import record_security_event
from core.auth.models import Passkey, RecoveryCode, StaffUser, TotpDevice
from core.domain.clock import Clock
from core.domain.errors import DomainError
from core.permissions.application.access import AccessDeniedError, require_permission
from core.permissions.registry import ACCESS_MANAGE
from core.permissions.roles import Role

ACCOUNT_DISABLED = "account.disabled"
SECOND_FACTOR_RESET = "second_factor.reset"


class LastOwnerError(DomainError, code="last_owner"):
    """Without an active owner nobody could manage accounts."""


@transaction.atomic
def disable_account(user: StaffUser, *, actor: StaffUser, clock: Clock) -> None:
    """Ends every session of this person; enabling the account later does not bring them back."""
    actor, user = lock_actor_and_subject(actor, user)
    require_permission(actor, ACCESS_MANAGE)
    if not user.is_active:
        return
    if not _other_active_owner_exists(user):
        raise LastOwnerError
    user.is_active = False
    user.session_version += 1
    user.save(update_fields=["is_active", "session_version"])
    record_security_event(ACCOUNT_DISABLED, actor=actor, subject=user, clock=clock)


@transaction.atomic
def reset_second_factor(user: StaffUser, *, actor: StaffUser, clock: Clock) -> None:
    """For a lost or replaced phone: the next login enrolls a new device."""
    actor, user = lock_actor_and_subject(actor, user)
    if actor != user:
        require_permission(actor, ACCESS_MANAGE)
    elif not user.is_active:
        raise AccessDeniedError
    TotpDevice.objects.filter(user=user).delete()
    RecoveryCode.objects.filter(user=user).delete()
    Passkey.objects.filter(user=user).delete()
    user.session_version += 1
    user.save(update_fields=["session_version"])
    record_security_event(SECOND_FACTOR_RESET, actor=actor, subject=user, clock=clock)


def _other_active_owner_exists(user: StaffUser) -> bool:
    owners = StaffUser.objects.filter(role=Role.OWNER, is_active=True)
    return owners.exclude(pk=user.pk).exists()
