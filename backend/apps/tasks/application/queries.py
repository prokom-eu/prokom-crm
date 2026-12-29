from datetime import datetime
from uuid import UUID

from apps.tasks.models import Comment, Promise, Task
from apps.tasks.permissions import TASKS_VIEW
from core.auth.models import StaffUser
from core.permissions.application.access import require_permission
from core.permissions.application.records import visible


def broken_promises(user: StaffUser, *, now: datetime) -> list[Promise]:
    """What this person has promised and not done in time: a part of "Wymaga reakcji"."""
    require_permission(user, TASKS_VIEW)
    mine = Promise.objects.filter(promised_by=user, kept_at=None, due_at__lte=now)
    return list(visible(user, mine).order_by("due_at", "id"))


def tasks_to_do(user: StaffUser) -> list[Task]:
    """Of this person, the most urgent first."""
    require_permission(user, TASKS_VIEW)
    mine = Task.objects.filter(assignee=user, done_at=None)
    return list(visible(user, mine).order_by("due_at", "id"))


def comments_on(user: StaffUser, case_id: UUID) -> list[Comment]:
    require_permission(user, TASKS_VIEW)
    comments = Comment.objects.filter(case_id=case_id).select_related("author")
    return list(visible(user, comments).order_by("id"))
