"""Cases, tasks and drafts for tests of the apps that work on them (why: `tests/company.py`)."""

from datetime import datetime
from uuid import UUID

from apps.capture.tests.builders import draft_of
from apps.cases.domain.progress import Outcome
from apps.cases.models import Case
from apps.cases.tests.builders import (
    closed,
    led_by,
    new_case,
    new_fault,
    reason,
    start_data,
    won,
)
from apps.tasks.tests.builders import promise_of, task_for

__all__ = [
    "all_cases",
    "closed",
    "draft_of",
    "give_customer",
    "led_by",
    "new_case",
    "new_fault",
    "promise_of",
    "start_data",
    "task_for",
    "why_lost",
    "why_won",
    "won",
]


def all_cases() -> list[tuple[UUID | None, datetime, UUID | None]]:
    """The customer, when they asked and who leads the case."""
    return [*Case.objects.order_by("id").values_list("customer_id", "reported_at", "owner_id")]


def why_won() -> UUID:
    """A reason from the list, for whoever closes a case."""
    return reason(Outcome.WON).pk


def why_lost() -> UUID:
    return reason(Outcome.LOST).pk


def give_customer(case_id: UUID, customer_id: UUID) -> None:
    """As if somebody had just changed it on the card of the case."""
    Case.objects.filter(pk=case_id).update(customer_id=customer_id)
