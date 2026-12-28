"""Zakłada świeże konto na jeden test. Uruchamia je `person.ts`, tylko lokalnie i w CI.

Hasło wymyśla test i podaje na wejściu; skrypt niczego nie wypisuje, bo wyjście trafia do logów.
Wywołanie: account.py ROLA ADRES IMIĘ
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "backend"))
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings.dev"

import django

django.setup()

from django.contrib.auth.hashers import make_password

from core.auth.management.commands.seed_demo import is_local_work
from core.auth.models import StaffUser
from core.permissions.roles import Role

if not is_local_work():
    sys.exit("Konta do prób powstają tylko lokalnie.")

role, email, full_name = sys.argv[1:]
password = make_password(sys.stdin.read())
StaffUser.objects.create(email=email, full_name=full_name, role=Role(role), password=password)
