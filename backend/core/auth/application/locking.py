"""One way to lock accounts, so parallel changes wait for each other instead of deadlocking.

It also stops a request that began before the person changed the password, reset the second factor
or was disabled. Such a request may belong to a thief who has just lost the session.
"""

from django.db.models import Q

from core.auth.models import StaffUser
from core.permissions.application.access import AccessDeniedError
from core.permissions.roles import Role


class AccountChangedError(AccessDeniedError, code="account_changed"):
    """Something has ended the sessions of this person since the request began."""


def lock_as_seen(user: StaffUser) -> StaffUser:
    """The account as it is now. For changes that a person makes in their own account."""
    current = StaffUser.objects.select_for_update(no_key=True).get(pk=user.pk)
    _require_unchanged(user, current)
    return current


def lock_actor_and_subject(actor: StaffUser, subject: StaffUser) -> tuple[StaffUser, StaffUser]:
    """Both people as they are now. For changes that one person makes in the account of another."""
    active_owners = Q(role=Role.OWNER, is_active=True)
    # why: always the same order, and owners together, so two of them cannot disable each other.
    # `no_key` lets others still write records that point at these accounts.
    people = {
        person.pk: person
        for person in StaffUser.objects.select_for_update(no_key=True)
        .filter(active_owners | Q(pk__in=[actor.pk, subject.pk]))
        .order_by("pk")
    }
    _require_unchanged(actor, people[actor.pk])
    return people[actor.pk], people[subject.pk]


def _require_unchanged(seen: StaffUser, current: StaffUser) -> None:
    if not current.is_active or current.session_version != seen.session_version:
        raise AccountChangedError
