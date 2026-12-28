"""Who somebody is, for a reaction to an event: it works on identifiers and not on models."""

from uuid import UUID

from django.db.models import QuerySet

from core.auth.models import StaffUser
from core.permissions.roles import Role


def owners() -> QuerySet[StaffUser]:
    """Also the disabled ones: a thief may turn an owner off first and open the doors later."""
    return StaffUser.objects.filter(role=Role.OWNER)


def person_and_owners_if_owner(person: UUID) -> QuerySet[StaffUser]:
    """An account of an owner opens everything, so it concerns every owner."""
    themself = StaffUser.objects.filter(pk=person)
    return themself | owners() if themself.filter(role=Role.OWNER).exists() else themself


def name_of(person: UUID | None) -> str:
    found = StaffUser.objects.filter(pk=person).first() if person else None
    # why: a missing name must not stop a warning.
    return found.full_name if found else "nieznana osoba"
