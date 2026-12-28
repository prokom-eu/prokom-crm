"""The application's own database account cannot rewrite history (docs/21 §2, step 0.4, KA8).

A thief who can run any SQL as the application still leaves the event log untouched. Every test of
the project runs on this account, so a right that the application lacks shows up everywhere.
"""

import pytest
from django.conf import settings
from django.db import DatabaseError, connection, transaction

from core.auth.tests.builders import NOW, staff
from core.events.tests.builders import an_event
from core.permissions.roles import Role
from core.settings.models import Setting

pytestmark = pytest.mark.django_db


def ask(sql: str) -> list[tuple[object, ...]]:
    with connection.cursor() as cursor:
        cursor.execute(sql)
        return list(cursor.fetchall())


def test_tests_use_the_account_of_the_application() -> None:
    assert ask("SELECT session_user, current_user") == [(settings.DATABASE_APP_ROLE,) * 2]


def test_the_account_is_an_ordinary_one() -> None:
    [rights] = ask(
        "SELECT rolsuper, rolcreaterole, rolcreatedb, rolreplication, rolbypassrls"
        " FROM pg_roles WHERE rolname = current_user"
    )

    assert not any(rights)


def test_the_account_belongs_to_no_other_account() -> None:
    assert ask("SELECT 1 FROM pg_auth_members WHERE member = current_user::regrole") == []


def test_the_account_owns_nothing() -> None:
    assert ask("SELECT relname FROM pg_class WHERE relowner = current_user::regrole") == []


@pytest.mark.parametrize(
    "attack",
    [
        "UPDATE core_events_event SET type = 'forged.event'",
        "UPDATE core_events_event SET type = 'forged.event' WHERE false",
        "DELETE FROM core_events_event",
        "TRUNCATE core_events_event",
        "TRUNCATE core_events_event CASCADE",
        "ALTER TABLE core_events_event DISABLE TRIGGER ALL",
        "ALTER TABLE core_events_event RENAME TO old_events",
        "CREATE RULE hide AS ON INSERT TO core_events_event DO INSTEAD NOTHING",
        "INSERT INTO core_events_event SELECT * FROM core_events_event"
        " ON CONFLICT (id) DO UPDATE SET type = 'forged.event'",
        "SELECT * FROM core_events_event FOR UPDATE",
        "CREATE OR REPLACE FUNCTION core_events_append_only() RETURNS trigger"
        " LANGUAGE plpgsql AS 'BEGIN RETURN NULL; END'",
        "SET session_replication_role = replica",
        "SET ROLE prokom",
        "CREATE TABLE public.shadow_events (id int)",
        # why: a temporary table of the same name would hide the log from the code that reads it.
        "CREATE TEMPORARY TABLE core_events_event (id uuid)",
        "UPDATE django_migrations SET name = 'x'",
        "DELETE FROM django_migrations",
    ],
)
def test_the_event_log_survives_any_statement_of_the_application(attack: str) -> None:
    event = an_event()

    with (
        pytest.raises(DatabaseError, match=r"permission denied|must be owner"),
        transaction.atomic(),
        connection.cursor() as cursor,
    ):
        cursor.execute(attack)

    assert ask("SELECT id, type FROM core_events_event") == [(event.pk, event.type)]


@pytest.mark.parametrize(
    "attack",
    [
        "UPDATE core_settings_setting SET value = '1'",
        "UPDATE core_settings_setting SET valid_from = now()",
        "DELETE FROM core_settings_setting",
        "TRUNCATE core_settings_setting",
    ],
)
def test_the_history_of_settings_can_only_be_closed(attack: str) -> None:
    """Otherwise nobody could tell which limit was really valid during an incident."""
    owner = staff(role=Role.OWNER)
    Setting.objects.create(key="example.limit", value=30, valid_from=NOW, changed_by=owner)

    with (
        pytest.raises(DatabaseError, match="permission denied"),
        transaction.atomic(),
        connection.cursor() as cursor,
    ):
        cursor.execute(attack)

    assert Setting.objects.update(valid_to=NOW) == 1
