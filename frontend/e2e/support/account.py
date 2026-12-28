"""Świeże konto na jeden test, wypisane jako JSON. Uruchamia je `person.ts`, tylko lokalnie i w CI.

Osobne konto, bo kod z telefonu działa raz, a testy biegną równolegle.
"""

import json
import os
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "backend"))
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings.dev"

import django

django.setup()

import pyotp
from django.conf import settings
from django.db import connection

from core.auth.application.totp import begin_enrollment, confirm_enrollment
from core.auth.management.commands.seed_demo import LOCAL_HOSTS
from core.auth.tests.builders import PASSWORD, staff
from core.calendar.clock import FixedClock, SystemClock
from core.domain.ids import new_id
from core.permissions.roles import Role

if not settings.DEBUG or connection.settings_dict["HOST"] not in LOCAL_HOSTS:
    sys.exit("Konta do prób mają jawne hasło: tylko do pracy lokalnej.")

role = Role(sys.argv[1])
person = staff(f"proba-{new_id()}@example.test", role=role, full_name="Paulina Próbna")
# Włączona przed chwilą, więc bieżący kod z telefonu jest jeszcze niewykorzystany.
earlier = FixedClock(SystemClock().now() - timedelta(minutes=5))
secret = begin_enrollment(person).secret
code = pyotp.TOTP(secret).at(earlier.now())
recovery_codes = confirm_enrollment(person, code, clock=earlier)
print(
    json.dumps(
        {
            "email": person.email,
            "password": PASSWORD,
            "secret": secret,
            "recoveryCodes": recovery_codes,
        }
    )
)
