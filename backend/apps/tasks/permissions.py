from typing import Any

from django.db.models import Model, Q, QuerySet

from apps.tasks.models import Comment, Promise, Task
from core.auth.models import StaffUser
from core.modules.registry import Module
from core.permissions.application.access import lines_switched_on
from core.permissions.application.records import RecordRule
from core.permissions.registry import Permission
from core.permissions.roles import Role

# The menu gets its entry together with the screen (step 1.6).
MODULE = Module("tasks", "Zadania", on_from_start=True)

TASKS_VIEW = "tasks.view"
TASKS_EDIT = "tasks.edit"
PERMISSIONS = (
    Permission(TASKS_VIEW, "Zadania, obietnice i komentarze", {Role.SALES}),
    Permission(TASKS_EDIT, "Dodawanie i kończenie zadań, komentowanie", {Role.SALES}),
)


def tasks_of(user: StaffUser, tasks: QuerySet[Task]) -> QuerySet[Task]:
    return tasks.filter(_of_my_lines(user) | Q(line="") & (Q(assignee=user) | Q(created_by=user)))


def promises_of(user: StaffUser, promises: QuerySet[Promise]) -> QuerySet[Promise]:
    return promises.filter(_of_my_lines(user) | Q(line="", promised_by=user))


def comments_of(user: StaffUser, comments: QuerySet[Comment]) -> QuerySet[Comment]:
    return comments.filter(_of_my_lines(user))


def _of_my_lines(user: StaffUser) -> Q:
    return Q(line__in=lines_switched_on(user))


RECORD_RULES: tuple[tuple[type[Model], RecordRule[Any]], ...] = (
    (Task, tasks_of),
    (Promise, promises_of),
    (Comment, comments_of),
)
