"""KA1: the database refuses to change or remove an event, whoever asks.

The account of the application has no right to try (tests/security/test_database_account.py), so
here the owner of the tables tries: the account of migrations and of a person repairing the data.
"""

from collections.abc import Iterator

import pytest
from django.db import DatabaseError
from django.db.backends.base.base import BaseDatabaseWrapper

EVENT = """
    INSERT INTO core_events_event
        (id, type, schema_version, occurred_at, actor_kind, actor_id, automation, correlation_id,
         subject_kind, payload)
    VALUES (gen_random_uuid(), 'example.changed', 1, now(), 'human', gen_random_uuid(), '',
         gen_random_uuid(),
         '', '{}')
"""


@pytest.fixture
def owner(owner_connection: BaseDatabaseWrapper) -> Iterator[BaseDatabaseWrapper]:
    owner_connection.set_autocommit(False)
    with owner_connection.cursor() as cursor:
        cursor.execute(EVENT)
    yield owner_connection
    owner_connection.rollback()


@pytest.mark.parametrize(
    "change",
    [
        "UPDATE core_events_event SET type = 'forged.event'",
        "DELETE FROM core_events_event",
        "TRUNCATE core_events_event CASCADE",
        "INSERT INTO core_events_event SELECT * FROM core_events_event"
        " ON CONFLICT (id) DO UPDATE SET type = 'forged.event'",
    ],
)
def test_even_the_owner_of_the_table_cannot_change_an_event(
    change: str, owner: BaseDatabaseWrapper
) -> None:
    with pytest.raises(DatabaseError, match="append-only"), owner.cursor() as cursor:
        cursor.execute(change)
