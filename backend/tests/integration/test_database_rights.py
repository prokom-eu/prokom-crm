from io import StringIO

import pytest
from django.core.management import CommandError, call_command
from django.db import connection, connections
from django.db.backends.base.base import BaseDatabaseWrapper

from core.database_account import grant_application_rights

pytestmark = pytest.mark.django_db

EVENTS = "core_events_event"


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
        cursor.execute("GRANT ALL ON core_events_event TO prokom_app")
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
    tables = set(connection.introspection.table_names()) - {EVENTS, "django_migrations"}

    odd = {
        table: rights
        for table in tables
        if (rights := rights_to(table, connection)) != {"SELECT", "INSERT", "UPDATE", "DELETE"}
    }

    assert tables
    assert odd == {}


def test_check_accepts_the_account_of_the_application() -> None:
    answer = StringIO()

    call_command("check_database_account", stdout=answer)

    assert "prokom_app" in answer.getvalue()


def test_check_refuses_an_account_that_can_rewrite_history(owner: BaseDatabaseWrapper) -> None:
    assert owner.alias

    with pytest.raises(CommandError, match=EVENTS):
        call_command("check_database_account", database="owner")
