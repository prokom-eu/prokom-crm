"""`make seed` acts as other people, so it must never work outside the developer's computer."""

import pytest
from django.core.management import CommandError, call_command
from django.db import connection
from django.test import override_settings

from apps.customers.application.dto import CustomerFilters
from apps.customers.application.queries import customer_list
from apps.today.practice.filling import NotLocalWorkError, fill
from apps.today.practice.moments import PracticeDay
from core.auth.management.commands.seed_demo import PEOPLE
from core.auth.models import StaffUser
from core.calendar.clock import SystemClock
from core.permissions.roles import Role
from core.settings.application.company import company_calendar
from tests.work import start_data

pytestmark = pytest.mark.django_db


@pytest.fixture
def accounts() -> dict[Role, StaffUser]:
    start_data()
    with override_settings(DEBUG=True):
        call_command("seed_demo")
    return {role: StaffUser.objects.get(email=PEOPLE[role][0]) for role in (Role.OWNER, Role.SALES)}


def assert_refused(accounts: dict[Role, StaffUser]) -> None:
    with pytest.raises(CommandError, match="tylko do pracy lokalnej"):
        call_command("seed_day")
    with pytest.raises(NotLocalWorkError):
        fill(accounts, PracticeDay(SystemClock().now(), company_calendar()))

    assert not customer_list(accounts[Role.OWNER], CustomerFilters()).rows


def test_practice_day_is_never_for_a_server(accounts: dict[Role, StaffUser]) -> None:
    assert_refused(accounts)


@override_settings(DEBUG=True)
def test_distant_database_is_refused(
    accounts: dict[Role, StaffUser], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(connection.settings_dict, "HOST", "db.example.test")

    assert_refused(accounts)
