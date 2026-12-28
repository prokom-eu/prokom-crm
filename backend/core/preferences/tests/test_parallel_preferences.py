from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from typing import Any

import pytest
from django.db import connections

from core.auth.tests.builders import staff
from core.preferences.application.preferences import change_preferences, preferences_of

pytestmark = pytest.mark.django_db(transaction=True)


def test_first_choices_made_at_once_on_two_devices_both_stay() -> None:
    anna = staff()
    changes: list[dict[str, Any]] = [{"theme": "dark"}, {"text_size": "larger"}]
    start = Barrier(len(changes))

    def choose(change: dict[str, Any]) -> None:
        try:
            start.wait(3)
            change_preferences(anna, change)
        finally:
            connections.close_all()

    with ThreadPoolExecutor(len(changes)) as pool:
        list(pool.map(choose, changes))

    mine = preferences_of(anna)
    assert (mine.theme, mine.text_size) == ("dark", "larger")
