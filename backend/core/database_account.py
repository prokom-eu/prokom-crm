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


# What an account must not be able to do besides changing the append-only tables.
_FORBIDDEN = {
    "may change the schema": """
        SELECT pg_has_role(nspowner, 'MEMBER') OR has_schema_privilege(oid, 'CREATE')
        FROM pg_namespace WHERE nspname = 'public'
    """,
    "may change the database": """
        SELECT pg_has_role(datdba, 'MEMBER') OR has_database_privilege(oid, 'CREATE')
        FROM pg_database WHERE datname = current_database()
    """,
    # why: a temporary table named like the log hides it from the code that reads it.
    "may hide a table": "SELECT has_database_privilege(current_database(), 'TEMPORARY')",
}
_OWNED_TABLES = """
    SELECT count(*) FROM pg_class
    WHERE relnamespace = 'public'::regnamespace AND relkind IN ('r', 'p')
    AND pg_has_role(relowner, 'MEMBER')
"""
# why: asks about columns, because a right to one of them does not show as a right to the table.
_CHANGES = {
    "UPDATE": "SELECT has_any_column_privilege(%s, 'UPDATE')",
    "DELETE": "SELECT has_table_privilege(%s, 'DELETE')",
    "TRUNCATE": "SELECT has_table_privilege(%s, 'TRUNCATE')",
}


class NotMigratedError(RuntimeError):
    """The database has no tables yet, so there is nothing to say about rights."""


def grant_application_rights(*, using: str, **_kwargs: Any) -> None:
    """Runs after every migration, so a new table is usable and an append-only one stays closed."""
    connection = connections[using]
    quote = connection.ops.quote_name
    role = quote(settings.DATABASE_APP_ROLE)
    database = quote(connection.settings_dict["NAME"])
    with transaction.atomic(using=using), connection.cursor() as cursor:
        cursor.execute(f"REVOKE TEMPORARY ON DATABASE {database} FROM PUBLIC, {role}")
        for table in connection.introspection.table_names(cursor):
            cursor.execute(f"REVOKE ALL ON {quote(table)} FROM PUBLIC, {role}")
            cursor.execute(f"GRANT {_rights_to(table)} ON {quote(table)} TO {role}")


def excessive_rights(*, using: str) -> list[str]:
    """What the current account could do to rewrite history; empty for a proper one."""
    with connections[using].cursor() as cursor:
        _require_migrated(cursor)
        count = _ask(cursor, _OWNED_TABLES)
        found = [f"owns {count} tables"] if count else []
        found += [name for name, question in _FORBIDDEN.items() if _ask(cursor, question)]
        return found + [
            f"may {change} in {table}"
            for table in sorted(append_only_tables())
            for change, question in _CHANGES.items()
            if _ask(cursor, question, table)
        ]


def append_only_tables() -> set[str]:
    return {
        model._meta.db_table for model in apps.get_models() if getattr(model, "append_only", False)
    }


def _rights_to(table: str) -> str:
    if table == MIGRATIONS_TABLE:
        return READ
    if table in append_only_tables():
        return APPEND
    column = _only_changes().get(table)
    return f"{APPEND}, UPDATE ({column})" if column else CHANGE


def _only_changes() -> dict[str, str]:
    """Tables with a history: the one column that may still change in a saved row."""
    return {
        model._meta.db_table: model.only_change
        for model in apps.get_models()
        if hasattr(model, "only_change")
    }


def _require_migrated(cursor: CursorWrapper) -> None:
    for table in append_only_tables():
        if _ask(cursor, "SELECT to_regclass(%s) IS NULL", table):
            raise NotMigratedError(table)


def _ask(cursor: CursorWrapper, question: str, *parameters: str) -> int:
    cursor.execute(question, parameters)
    [answer] = cursor.fetchone()
    return int(answer)
