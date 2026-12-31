"""The practice day for tests of `make seed`."""

from datetime import datetime

import time_machine
from django.core.management import call_command
from django.test import override_settings

from core.auth.management.commands.seed_demo import PEOPLE
from core.auth.models import StaffUser
from core.calendar.business_calendar import COMPANY_ZONE
from core.permissions.roles import Role
from tests.work import start_data

WORKING_DAY = datetime(2027, 1, 14, 10, 0, tzinfo=COMPANY_ZONE)


def seed(at: datetime = WORKING_DAY) -> None:
    start_data()
    with time_machine.travel(at, tick=False), override_settings(DEBUG=True):
        call_command("seed_demo")
        call_command("seed_day")


def practising(role: Role) -> StaffUser:
    return StaffUser.objects.get(email=PEOPLE[role][0])
