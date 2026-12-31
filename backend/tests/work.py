"""Cases for tests of the apps that work on them (why here: `tests/company.py`)."""

from datetime import datetime
from uuid import UUID

from apps.cases.models import Case
from apps.cases.tests.builders import closed, led_by, new_case, start_data, won

__all__ = ["all_cases", "closed", "led_by", "new_case", "start_data", "won"]


def all_cases() -> list[tuple[UUID | None, datetime, UUID | None]]:
    """The customer, when they asked and who leads the case."""
    return [*Case.objects.order_by("id").values_list("customer_id", "reported_at", "owner_id")]
