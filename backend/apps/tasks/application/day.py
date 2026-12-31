"""What the screen of the day asks this app about (docs/06 §5)."""

from datetime import datetime
from uuid import UUID

from django.db.models import Q

from apps.tasks.application.dto import DayWork
from apps.tasks.application.rows import work_rows
from apps.tasks.models import Promise, Task
from apps.tasks.permissions import MODULE, TASKS_VIEW
from core.auth.models import StaffUser
from core.modules.application.queries import is_on
from core.permissions.application.access import has_permission


def day_work(
    user: StaffUser, *, person_id: UUID | None, until: datetime, since: datetime
) -> DayWork:
    """Of one person, or of everybody whose work this user may see. Nothing without the right."""
    if not is_on(MODULE.code, user) or not has_permission(user, TASKS_VIEW):
        return DayWork()
    whose_task, whose_word = Q(), Q()
    done, kept = Q(done_at__gte=since), Q(kept_at__gte=since)
    if person_id:
        whose_task, whose_word = Q(assignee=person_id), Q(promised_by=person_id)
        done, kept = done & Q(done_by=person_id), kept & Q(kept_by=person_id)
    waiting = work_rows(
        user,
        Task.objects.filter(whose_task, done_at=None, due_at__lt=until),
        Promise.objects.filter(whose_word, kept_at=None, due_at__lt=until),
    )
    ready = work_rows(user, Task.objects.filter(done), Promise.objects.filter(kept))
    return DayWork(
        tasks=waiting.tasks,
        promises=waiting.promises,
        done=ready.tasks,
        kept=ready.promises,
        has_more=waiting.has_more,
    )
