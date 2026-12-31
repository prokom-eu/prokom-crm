"""Who may approve an offer today (docs/07 §3, ADR 0016)."""

from datetime import date
from uuid import UUID

from django.db.models import QuerySet

from apps.offers.models import ApprovalDelegate
from apps.offers.permissions import OFFERS_APPROVE
from core.auth.application.people import owners
from core.auth.models import StaffUser
from core.permissions.application.access import AccessDeniedError, has_permission


def deputies_on(day: date) -> list[ApprovalDelegate]:
    """Both the first and the last day count.

    Only of somebody who may still approve: a right that is gone cannot be lent.
    """
    named = ApprovalDelegate.objects.filter(ended_at=None, first_day__lte=day, last_day__gte=day)
    in_order = named.select_related("person", "set_by").order_by("set_at")
    return [one for one in in_order if has_permission(one.set_by, OFFERS_APPROVE)]


def is_deputy(person: StaffUser, day: date) -> bool:
    return any(one.person_id == person.pk for one in deputies_on(day))


def concerned_by_deputy(person_id: UUID) -> QuerySet[StaffUser]:
    """Whoever gets the right to approve, and every owner: one of them has given it away."""
    return owners() | StaffUser.objects.filter(pk=person_id)


def may_approve(person: StaffUser, day: date) -> bool:
    return has_permission(person, OFFERS_APPROVE) or is_deputy(person, day)


def require_approver(person: StaffUser, day: date) -> None:
    if not may_approve(person, day):
        raise AccessDeniedError(permission=OFFERS_APPROVE)
