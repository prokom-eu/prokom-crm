"""Who may take care of a record: a question of every app whose records have an owner."""

from dataclasses import dataclass, field
from uuid import UUID

from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.permissions.application.access import has_permission, lines_switched_on
from core.permissions.models import AccessSwitch
from core.permissions.roles import Role
from core.permissions.switches import SwitchKind


@dataclass(frozen=True, slots=True)
class PossibleOwner:
    id: UUID
    name: str = field(repr=False)
    # They decide of which records.
    lines: tuple[BusinessLine, ...]


def people_who(permission: str) -> list[PossibleOwner]:
    team = StaffUser.objects.filter(is_active=True).order_by("full_name", "pk")
    switched_on = set(
        AccessSwitch.objects.filter(kind=SwitchKind.LINE, enabled=True).values_list(
            "user", "target"
        )
    )
    owners = [
        PossibleOwner(
            one.pk,
            one.full_name,
            tuple(
                line
                for line in BusinessLine
                if one.role == Role.OWNER or (one.pk, line) in switched_on
            ),
        )
        for one in team
        if has_permission(one, permission)
    ]
    return [one for one in owners if one.lines]


def lines_of(user: StaffUser) -> tuple[BusinessLine, ...]:
    if user.role == Role.OWNER:
        return tuple(BusinessLine)
    switched_on = lines_switched_on(user)
    return tuple(line for line in BusinessLine if line in switched_on)
