"""Practice accounts for local work (`make seed`). People and addresses are made up."""

from typing import Any
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from core.auth.models import StaffUser
from core.permissions.roles import Role

# Public on purpose, so this command must never work on a server.
PASSWORD = "cwiczenia-na-sucho"  # noqa: S105 why: public  # pragma: allowlist secret
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
PEOPLE = {
    Role.OWNER: ("szef@example.test", "Olga Ćwiczebna"),
    Role.SALES: ("handlowiec@example.test", "Hubert Ćwiczebny"),
    Role.SHOP: ("sklep@example.test", "Sylwia Ćwiczebna"),
    Role.TIME_ONLY: ("teren@example.test", "Tomasz Ćwiczebny"),
}


def is_local_work() -> bool:
    """`manage.py` started on a server without its settings runs with the development ones."""
    database = connection.settings_dict
    # why: `localhost` with another port may be a tunnel to a distant database.
    local_port = urlsplit(f"//{settings.LOCAL_DATABASE}").port
    is_local_database = database["HOST"] in LOCAL_HOSTS and str(database["PORT"]) == str(local_port)
    return settings.DEBUG and is_local_database


class Command(BaseCommand):
    help = "Zakłada konta ćwiczebne, po jednym na rolę. Działa tylko lokalnie."

    def handle(self, *_args: Any, **_options: Any) -> None:
        if not is_local_work():
            raise CommandError("Konta ćwiczebne mają jawne hasło: tylko do pracy lokalnej.")  # noqa: TRY003 why: one use
        for role, (email, full_name) in PEOPLE.items():
            StaffUser.objects.get_or_create(
                email=email,
                defaults={
                    "full_name": full_name,
                    "role": role,
                    "password": make_password(PASSWORD),
                },
            )
            self.stdout.write(f"{role}: {email}")
        self.stdout.write("Hasło jest w core/auth/management/commands/seed_demo.py.")
