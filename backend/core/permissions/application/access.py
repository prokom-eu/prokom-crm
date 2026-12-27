"""May this person do this? Checked here for every action, never on the screen (docs/05 §2)."""

from collections.abc import Mapping

from core.auth.models import StaffUser
from core.domain.errors import DomainError
from core.permissions.models import AccessSwitch
from core.permissions.registry import Permission, registry
from core.permissions.roles import Role
from core.permissions.switches import SwitchKind


class AccessDeniedError(DomainError, code="access_denied"):
    """Carries `permission`: the code this person lacks."""


def has_permission(user: StaffUser, code: str) -> bool:
    permission = registry.get(code)
    switches = _switches(user) if permission.switch else {}
    return _is_granted(user, permission, switches)


def require_permission(user: StaffUser, code: str) -> None:
    if not has_permission(user, code):
        raise AccessDeniedError(permission=code)


def permissions_of(user: StaffUser) -> frozenset[str]:
    switches = _switches(user)
    return frozenset(
        permission.code for permission in registry if _is_granted(user, permission, switches)
    )


def switched_on(user: StaffUser, kind: SwitchKind) -> frozenset[str]:
    """Lines or modules turned on for this person."""
    enabled = AccessSwitch.objects.filter(user=user, kind=kind, enabled=True)
    return frozenset(enabled.values_list("target", flat=True))


def _switches(user: StaffUser) -> Mapping[str, bool]:
    return dict(AccessSwitch.objects.filter(user=user, target="").values_list("kind", "enabled"))


def _is_granted(user: StaffUser, permission: Permission, switches: Mapping[str, bool]) -> bool:
    if not user.is_active:
        return False
    if user.role == Role.OWNER:
        return True
    by_role = user.role in permission.roles
    return switches.get(permission.switch, by_role) if permission.switch else by_role
