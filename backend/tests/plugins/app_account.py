"""Tests run on the database account of the application, not on the owner of the tables.

The owner creates the test database and removes it. In between only the ordinary account works, so
a right that the application lacks breaks a test here instead of a screen on the server.
"""

from collections.abc import Iterable, Iterator

import pytest
from django.apps import apps
from django.conf import settings
from django.db import connection
from django.db.backends.base.base import BaseDatabaseWrapper
from django.db.models.signals import post_migrate
from pytest_django import DjangoDbBlocker

from core.database_account import grant_application_rights

OWNER = {name: settings.DATABASES["default"][name] for name in ("USER", "PASSWORD")}


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup: None, django_db_blocker: DjangoDbBlocker) -> Iterator[None]:  # noqa: ARG001 why: pytest passes fixtures by name
    with django_db_blocker.unblock():
        _use_account(settings.DATABASE_APP_ACCOUNT)
        # why: Django reports emptying the tables as a migration, and this account grants nothing.
        post_migrate.disconnect(grant_application_rights, sender=apps.get_app_config("core_events"))
        connection.ops.execute_sql_flush = _flush_as_owner  # type: ignore[assignment, method-assign]  # why: only tests empty tables
    yield
    with django_db_blocker.unblock():
        _use_account(OWNER)


@pytest.fixture
def owner_connection(db: None) -> Iterator[BaseDatabaseWrapper]:  # noqa: ARG001 why: as above
    owner = _connect_as_owner()
    yield owner
    owner.close()


def _use_account(account: dict[str, str]) -> None:
    connection.close()
    # why: connections of other threads are made from the same dictionary.
    connection.settings_dict.update(account)


def _connect_as_owner() -> BaseDatabaseWrapper:
    owner = connection.copy()
    owner.settings_dict.update(OWNER)
    return owner


def _flush_as_owner(statements: Iterable[str]) -> None:
    """Tests that commit empty the tables afterwards; the log refuses that to everybody else."""
    owner = _connect_as_owner()
    with owner.cursor() as cursor:
        cursor.execute("SET session_replication_role = replica")
        for statement in statements:
            cursor.execute(statement)
    owner.close()
