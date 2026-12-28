"""Accounts for tests. People and addresses are made up."""

from datetime import UTC, datetime
from functools import cache

from django.contrib.auth.hashers import make_password

from core.auth.models import StaffUser
from core.calendar.clock import FixedClock
from core.permissions.roles import Role

PASSWORD = "Zielona-Herbata-17"  # pragma: allowlist secret
NOW = datetime(2027, 1, 14, 9, 0, tzinfo=UTC)
CLOCK = FixedClock(NOW)


@cache
def _password_hash() -> str:
    # why: Argon2 is slow on purpose; one hash is enough for all accounts of a test run.
    return make_password(PASSWORD)


def staff(
    email: str = "anna@example.test",
    *,
    role: Role = Role.SALES,
    is_active: bool = True,
    full_name: str = "Anna Testowa",
) -> StaffUser:
    return StaffUser.objects.create(
        email=email,
        full_name=full_name,
        role=role,
        is_active=is_active,
        password=_password_hash(),
    )
