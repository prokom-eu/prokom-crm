from typing import Any

from django.db.models import Model, QuerySet

from apps.customers.models import Customer, DuplicateCandidate
from core.auth.models import StaffUser
from core.modules.registry import Module
from core.permissions.application.access import lines_switched_on
from core.permissions.application.records import RecordRule
from core.permissions.registry import Permission
from core.permissions.roles import Role

# The menu gets its entry together with the screen (step 1.3).
MODULE = Module("customers", "Klienci", on_from_start=True)

CUSTOMERS_VIEW = "customers.view"
CUSTOMERS_EDIT = "customers.edit"
PERMISSIONS = (
    Permission(CUSTOMERS_VIEW, "Klienci", {Role.SALES}),
    Permission(CUSTOMERS_EDIT, "Dodawanie i zmiana klientów", {Role.SALES}),
)


def customers_of(user: StaffUser, customers: QuerySet[Customer]) -> QuerySet[Customer]:
    return customers.filter(lines__overlap=_lines(user))


def duplicates_of(
    user: StaffUser, pairs: QuerySet[DuplicateCandidate]
) -> QuerySet[DuplicateCandidate]:
    """Both cards: one alone would say that a customer of another line exists."""
    lines = _lines(user)
    return pairs.filter(first__lines__overlap=lines, second__lines__overlap=lines)


# People, addresses and consents are read only through their card, so they have no rule and a direct
# question about them is refused.
RECORD_RULES: tuple[tuple[type[Model], RecordRule[Any]], ...] = (
    (Customer, customers_of),
    (DuplicateCandidate, duplicates_of),
)


def _lines(user: StaffUser) -> list[str]:
    return sorted(lines_switched_on(user))
