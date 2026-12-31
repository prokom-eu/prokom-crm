"""Cases for tests of the apps that work on them (why here: `tests/company.py`)."""

from uuid import UUID

from apps.cases.domain.progress import Outcome
from apps.cases.models import Case
from apps.cases.tests.builders import closed, led_by, new_case, reason, won

__all__ = ["closed", "give_customer", "led_by", "new_case", "why_lost", "why_won", "won"]


def why_won() -> UUID:
    """A reason from the list, for whoever closes a case."""
    return reason(Outcome.WON).pk


def why_lost() -> UUID:
    return reason(Outcome.LOST).pk


def give_customer(case_id: UUID, customer_id: UUID) -> None:
    """As if somebody had just changed it on the card of the case."""
    Case.objects.filter(pk=case_id).update(customer_id=customer_id)
