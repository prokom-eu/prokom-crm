"""Who may approve an offer today (docs/07 §3, ADR 0016)."""

from datetime import date

from django.db.models import QuerySet

from apps.offers.models import ApprovalDelegate
from apps.offers.permissions import OFFERS_APPROVE
from core.auth.models import StaffUser
from core.permissions.application.access import AccessDeniedError, has_permission


def deputies_on(day: date) -> QuerySet[ApprovalDelegate]:
    """Both the first and the last day count."""
    return ApprovalDelegate.objects.filter(ended_at=None, first_day__lte=day, last_day__gte=day)


def is_deputy(person: StaffUser, day: date) -> bool:
    return deputies_on(day).filter(person=person).exists()


def may_approve(person: StaffUser, day: date) -> bool:
    return has_permission(person, OFFERS_APPROVE) or is_deputy(person, day)


def require_approver(person: StaffUser, day: date) -> None:
    if not may_approve(person, day):
        raise AccessDeniedError(permission=OFFERS_APPROVE)
