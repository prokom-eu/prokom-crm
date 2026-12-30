from typing import Any

from django.db.models import Model, QuerySet

from apps.cases.models import Case
from core.auth.models import StaffUser
from core.modules.registry import Module
from core.permissions.application.access import lines_switched_on
from core.permissions.application.records import RecordRule
from core.permissions.registry import Permission
from core.permissions.roles import Role

# The menu gets its entry together with the screen (step 1.6).
MODULE = Module("cases", "Sprawy", on_from_start=True)

CASES_VIEW = "cases.view"
CASES_EDIT = "cases.edit"
CASES_ASSIGN = "cases.assign"
PERMISSIONS = (
    Permission(CASES_VIEW, "Sprawy", {Role.SALES}),
    Permission(CASES_EDIT, "Prowadzenie spraw", {Role.SALES}),
    # Anybody may give away a case of their own; this right is about the cases of others.
    Permission(CASES_ASSIGN, "Przekazywanie cudzych spraw", set()),
)


def cases_of(user: StaffUser, cases: QuerySet[Case]) -> QuerySet[Case]:
    return cases.filter(line__in=lines_switched_on(user))


# Processes, stages and reasons are lists for everybody, read without a rule.
RECORD_RULES: tuple[tuple[type[Model], RecordRule[Any]], ...] = ((Case, cases_of),)
