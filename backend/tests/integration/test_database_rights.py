from io import StringIO

import pytest
from django.conf import settings
from django.core.management import CommandError, call_command
from django.db import connection, connections
from django.db.backends.base.base import BaseDatabaseWrapper

from core.database_account import append_only_tables, excessive_rights, grant_application_rights

pytestmark = pytest.mark.django_db

EVENTS = "core_events_event"
SETTINGS = "core_settings_setting"


@pytest.fixture
def owner(
    owner_connection: BaseDatabaseWrapper, monkeypatch: pytest.MonkeyPatch
) -> BaseDatabaseWrapper:
    monkeypatch.setitem(connections.settings, "owner", owner_connection.settings_dict)
    connections["owner"] = owner_connection
    return owner_connection


def rights_to(table: str, asking: BaseDatabaseWrapper) -> set[str]:
    kinds = ["SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE", "REFERENCES", "TRIGGER"]
    with asking.cursor() as cursor:
        cursor.execute(
            "SELECT kind FROM unnest(%s::text[]) kind"
            " WHERE has_table_privilege('prokom_app', %s, kind)",
            [kinds, table],
        )
        return {kind for (kind,) in cursor.fetchall()}


def test_migration_takes_back_rights_given_by_hand(owner: BaseDatabaseWrapper) -> None:
    with owner.cursor() as cursor:
        cursor.execute("GRANT ALL ON core_events_event TO prokom_app, PUBLIC")
        cursor.execute("GRANT UPDATE (type) ON core_events_event TO prokom_app")
    assert "UPDATE" in rights_to(EVENTS, owner)

    grant_application_rights(using="owner")

    assert rights_to(EVENTS, owner) == {"SELECT", "INSERT"}
    with owner.cursor() as cursor:
        cursor.execute(
            "SELECT has_any_column_privilege('prokom_app', 'core_events_event', 'UPDATE')"
        )
        assert cursor.fetchone() == (False,)


def test_every_other_table_can_be_changed_but_not_emptied_at_once() -> None:
    tables = set(connection.introspection.table_names()) - {EVENTS, SETTINGS, "django_migrations"}

    odd = {
        table: rights
        for table in tables
        if (rights := rights_to(table, connection)) != {"SELECT", "INSERT", "UPDATE", "DELETE"}
    }

    assert tables
    assert odd == {}


def test_history_of_settings_may_be_added_to_and_closed() -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT column_name FROM information_schema.column_privileges"
            " WHERE grantee = 'prokom_app' AND table_name = %s AND privilege_type = 'UPDATE'",
            [SETTINGS],
        )
        changeable = cursor.fetchall()

    assert rights_to(SETTINGS, connection) == {"SELECT", "INSERT"}
    assert changeable == [("valid_to",)]


def test_check_accepts_the_account_of_the_application() -> None:
    answer = StringIO()

    call_command("check_database_account", stdout=answer)

    assert "prokom_app" in answer.getvalue()


def test_check_refuses_the_account_of_migrations(owner: BaseDatabaseWrapper) -> None:  # noqa: ARG001 why: pytest passes fixtures by name
    with pytest.raises(CommandError, match=r"owns \d+ tables"):
        call_command("check_database_account", database="owner")


@pytest.mark.parametrize(
    ("mistake", "complaint"),
    [
        ("ALTER TABLE core_auth_staffuser OWNER TO {role}", "owns 1 tables"),
        ("ALTER SCHEMA public OWNER TO {role}", "may change the schema"),
        ("GRANT CREATE ON SCHEMA public TO {role}", "may change the schema"),
        ("GRANT CREATE ON DATABASE {database} TO {role}", "may change the database"),
        ("GRANT TEMPORARY ON DATABASE {database} TO {role}", "may hide a table"),
        ("GRANT UPDATE (type) ON core_events_event TO {role}", "may UPDATE in core_events_event"),
        ("GRANT DELETE ON core_events_event TO PUBLIC", "may DELETE in core_events_event"),
        ("GRANT TRUNCATE ON core_events_event TO {role}", "may TRUNCATE in core_events_event"),
    ],
)
def test_check_notices_every_way_to_rewrite_history(
    mistake: str, complaint: str, owner: BaseDatabaseWrapper
) -> None:
    owner.set_autocommit(False)
    role, database = settings.DATABASE_APP_ROLE, owner.settings_dict["NAME"]
    with owner.cursor() as cursor:
        cursor.execute(mistake.format(role=role, database=database))
        cursor.execute(f"SET LOCAL ROLE {role}")

    found = excessive_rights(using="owner")

    owner.rollback()
    assert found == [complaint]


def test_check_says_when_the_database_is_empty(owner: BaseDatabaseWrapper) -> None:
    owner.set_autocommit(False)
    with owner.cursor() as cursor:
        cursor.execute("ALTER TABLE core_events_event RENAME TO moved")

    with pytest.raises(CommandError, match="migrate"):
        call_command("check_database_account", database="owner")

    owner.rollback()


def test_every_append_only_table_has_its_trigger() -> None:
    before_update_delete_truncate = 2 + 16 + 8 + 32
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT relname FROM pg_trigger JOIN pg_class ON pg_class.oid = tgrelid"
            " WHERE tgtype & %(all)s = %(all)s AND tgenabled = 'O'",
            {"all": before_update_delete_truncate},
        )
        guarded = {table for (table,) in cursor.fetchall()}

    assert guarded == append_only_tables() != set()
