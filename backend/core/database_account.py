"""Rights of the account on which the application talks to the database (docs/05 §3).

Migrations run on the account that owns the tables. After them it gives the application the right
to work with rows and nothing more, so stolen code cannot rewrite the event log.
"""

from typing import Any

from django.apps import apps
from django.conf import settings
from django.db import connections, transaction
from django.db.backends.utils import CursorWrapper

READ = "SELECT"
APPEND = "SELECT, INSERT"
CHANGE = "SELECT, INSERT, UPDATE, DELETE"

MIGRATIONS_TABLE = "django_migrations"


def grant_application_rights(*, using: str, **_kwargs: Any) -> None:
    """Runs after every migration, so a new table is usable and an append-only one stays closed."""
    connection = connections[using]
    role = settings.DATABASE_APP_ROLE
    quote = connection.ops.quote_name
    with transaction.atomic(using=using), connection.cursor() as cursor:
        if _account(cursor) == role:
            # why: tests empty the tables on this account, and Django reports that as a migration.
            return
        # why: a temporary table named like the log would hide it from the code that reads it.
        database = quote(connection.settings_dict["NAME"])
        cursor.execute(f"REVOKE TEMPORARY ON DATABASE {database} FROM PUBLIC, {quote(role)}")
        for table in connection.introspection.table_names(cursor):
            cursor.execute(f"REVOKE ALL ON {quote(table)} FROM {quote(role)}")
            cursor.execute(f"GRANT {_rights_to(table)} ON {quote(table)} TO {quote(role)}")


def excessive_rights(*, using: str) -> list[str]:
    """What the current account could do to rewrite history; empty for a proper one."""
    connection = connections[using]
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT count(*) FROM pg_class JOIN pg_namespace n ON n.oid = relnamespace"
            " WHERE nspname = current_schema() AND relkind IN ('r', 'p')"
            " AND pg_has_role(relowner, 'MEMBER')"
        )
        [count] = cursor.fetchone()
        owned = [f"owns {count} tables"] if count else []
        return owned + [
            f"may {right} in {table}"
            for table in sorted(append_only_tables())
            for right in ("UPDATE", "DELETE", "TRUNCATE")
            if _may(cursor, right, table)
        ]


def append_only_tables() -> set[str]:
    return {
        model._meta.db_table for model in apps.get_models() if getattr(model, "append_only", False)
    }


def _rights_to(table: str) -> str:
    if table == MIGRATIONS_TABLE:
        return READ
    return APPEND if table in append_only_tables() else CHANGE


def _account(cursor: CursorWrapper) -> str:
    cursor.execute("SELECT current_user::text")
    [name] = cursor.fetchone()
    return str(name)


def _may(cursor: CursorWrapper, right: str, table: str) -> bool:
    cursor.execute("SELECT has_table_privilege(%s, %s)", [table, right])
    [answer] = cursor.fetchone()
    return bool(answer)
