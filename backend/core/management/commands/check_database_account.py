"""Stops a start on an account that could rewrite the event log (step 0.4, KA8).

A separate command, not a system check of Django: `migrate` runs those too, on the owner's account.
"""

from argparse import ArgumentParser
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.db import DEFAULT_DB_ALIAS, connections

from core.database_account import NotMigratedError, excessive_rights


class Command(BaseCommand):
    help = "Sprawdza, czy aplikacja łączy się z bazą zwykłym kontem, a nie właścicielem tabel."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("--database", default=DEFAULT_DB_ALIAS)

    def handle(self, *_args: Any, database: str, **_options: Any) -> None:
        account = connections[database].settings_dict["USER"]
        try:
            rights = excessive_rights(using=database)
        except NotMigratedError as error:
            raise CommandError(  # noqa: TRY003 why: one use
                "W tej bazie nie ma tabel systemu. Uruchom migracje (`make migrate`) i sprawdź, czy"
                " DATABASE_URL i DATABASE_OWNER_URL wskazują tę samą bazę."
            ) from error
        if rights:
            raise CommandError(  # noqa: TRY003 why: one use
                f"Konto bazy „{account}” ma za duże prawa: {'; '.join(rights)}."
                " W DATABASE_URL podaj konto aplikacji, a konta właściciela używaj do migracji."
            )
        self.stdout.write(f"Konto bazy „{account}” ma tylko prawa aplikacji.")
