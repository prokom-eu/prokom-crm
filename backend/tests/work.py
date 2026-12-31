"""Cases for tests of the apps that work on them (why here: `tests/company.py`)."""

from uuid import UUID

from apps.cases.domain.progress import Outcome
from apps.cases.tests.builders import closed, led_by, new_case, reason, won

__all__ = ["closed", "led_by", "new_case", "why_lost", "why_won", "won"]


def why_won() -> UUID:
    """A reason from the list, for whoever closes a case."""
    return reason(Outcome.WON).pk


def why_lost() -> UUID:
    return reason(Outcome.LOST).pk
