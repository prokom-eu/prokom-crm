from pathlib import Path

import pytest
from django.db import connection

from config.worktree import database_name

REPOSITORY = Path(__file__).resolve().parents[3]


@pytest.mark.django_db
def test_tests_run_in_the_database_of_this_worktree() -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_database()")
        (current,) = cursor.fetchone()

    assert current.startswith(database_name(REPOSITORY))
