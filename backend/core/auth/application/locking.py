"""One way to lock accounts, so parallel changes wait for each other instead of deadlocking."""

from django.db.models import Q

from core.auth.models import StaffUser
from core.permissions.roles import Role


def lock_actor_and_subject(actor: StaffUser, subject: StaffUser) -> tuple[StaffUser, StaffUser]:
    """Both people as they are now. The request may have read them before somebody changed them."""
    active_owners = Q(role=Role.OWNER, is_active=True)
    # why: always the same order, and owners together, so two of them cannot disable each other.
    # `no_key` lets others still write traces that point at these accounts.
    people = {
        person.pk: person
        for person in StaffUser.objects.select_for_update(no_key=True)
        .filter(active_owners | Q(pk__in=[actor.pk, subject.pk]))
        .order_by("pk")
    }
    return people[actor.pk], people[subject.pk]
