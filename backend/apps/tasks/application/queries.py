from datetime import datetime
from uuid import UUID

from apps.cases.application.work import case_for_work
from apps.tasks.application.dto import (
    CaseWork,
    CommentPage,
    CommentRow,
    MyWork,
)
from apps.tasks.application.rows import work_rows
from apps.tasks.models import Comment, Promise, Task
from apps.tasks.permissions import TASKS_VIEW
from core.auth.models import StaffUser
from core.permissions.application.access import require_permission
from core.permissions.application.records import visible

PAGE = 50


def my_work(user: StaffUser, *, now: datetime) -> MyWork:
    """What this person has to do, and what they have promised and not done in time.

    The second part belongs to "Wymaga reakcji" on the screen of the day.
    """
    require_permission(user, TASKS_VIEW)
    late = Promise.objects.filter(promised_by=user, kept_at=None, due_at__lte=now)
    rows = work_rows(user, Task.objects.filter(assignee=user, done_at=None), late)
    return MyWork(tasks=rows.tasks, broken_promises=rows.promises, has_more=rows.has_more)


def case_work(user: StaffUser, case_id: UUID) -> CaseWork:
    """Tasks and promises on the card of a case; what is still open comes first."""
    require_permission(user, TASKS_VIEW)
    case_for_work(user, case_id)
    of_case = {"case_id": case_id}
    rows = work_rows(user, Task.objects.filter(**of_case), Promise.objects.filter(**of_case))
    return CaseWork(tasks=rows.tasks, promises=rows.promises, has_more=rows.has_more)


def case_comments(user: StaffUser, case_id: UUID, *, before: UUID | None = None) -> CommentPage:
    """The newest first. `before` is the oldest one that the screen already has."""
    require_permission(user, TASKS_VIEW)
    case_for_work(user, case_id)
    comments = Comment.objects.filter(case_id=case_id)
    if before:
        comments = comments.filter(pk__lt=before)
    read = visible(user, comments).select_related("author").order_by("-id")[: PAGE + 1]
    rows = [
        CommentRow(one.pk, one.author_id, one.author.full_name, one.text, one.created_at)
        for one in read
    ]
    return CommentPage(tuple(rows[:PAGE]), has_more=len(rows) > PAGE)
