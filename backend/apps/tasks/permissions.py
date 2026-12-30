from typing import Any

from django.db.models import Model, Q, QuerySet

from apps.customers.application.work import seen_customers
from apps.tasks.models import Comment, Promise, Task
from core.auth.models import StaffUser
from core.modules.registry import Area, MenuItem, Module
from core.permissions.application.access import lines_switched_on
from core.permissions.application.records import RecordRule
from core.permissions.registry import Permission
from core.permissions.roles import Role

TASKS_VIEW = "tasks.view"
TASKS_EDIT = "tasks.edit"

MODULE = Module(
    "tasks",
    "Zadania",
    menu=(MenuItem("Zadania", "/zadania", Area.TODAY, TASKS_VIEW),),
    on_from_start=True,
)
PERMISSIONS = (
    Permission(TASKS_VIEW, "Zadania, obietnice i komentarze", {Role.SALES}),
    Permission(TASKS_EDIT, "Dodawanie i kończenie zadań, komentowanie", {Role.SALES}),
)


def tasks_of(user: StaffUser, tasks: QuerySet[Task]) -> QuerySet[Task]:
    mine = Q(assignee=user) | Q(created_by=user)
    return tasks.filter(_of_my_lines(user) | mine & _without_a_line(user))


def promises_of(user: StaffUser, promises: QuerySet[Promise]) -> QuerySet[Promise]:
    mine = Q(promised_by=user) | Q(created_by=user)
    return promises.filter(_of_my_lines(user) | mine & _without_a_line(user))


def comments_of(user: StaffUser, comments: QuerySet[Comment]) -> QuerySet[Comment]:
    return comments.filter(_of_my_lines(user))


def _of_my_lines(user: StaffUser) -> Q:
    return Q(line__in=lines_switched_on(user))


def _without_a_line(user: StaffUser) -> Q:
    """About nothing, or about a customer that this person still sees."""
    return Q(line="") & (Q(customer_id=None) | Q(customer_id__in=seen_customers(user)))


RECORD_RULES: tuple[tuple[type[Model], RecordRule[Any]], ...] = (
    (Task, tasks_of),
    (Promise, promises_of),
    (Comment, comments_of),
)
