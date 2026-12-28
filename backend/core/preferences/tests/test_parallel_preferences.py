from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from typing import Any

import pytest
from django.db import connections

from core.auth.models import StaffUser
from core.auth.tests.builders import staff
from core.preferences.application.preferences import change_preferences, preferences_of

pytestmark = pytest.mark.django_db(transaction=True)

CHANGES: list[dict[str, Any]] = [{"theme": "dark"}, {"text_size": "larger"}]
# why: one lucky order of threads could hide a lost change.
ROUNDS = 5


def choose_at_once(person: StaffUser) -> None:
    start = Barrier(len(CHANGES))

    def choose(change: dict[str, Any]) -> None:
        try:
            start.wait(3)
            change_preferences(person, change)
        finally:
            connections.close_all()

    with ThreadPoolExecutor(len(CHANGES)) as pool:
        list(pool.map(choose, CHANGES))


@pytest.mark.parametrize("has_chosen_before", [False, True])
def test_choices_made_at_once_on_two_devices_both_stay(has_chosen_before: bool) -> None:
    for number in range(ROUNDS):
        person = staff(f"osoba{number}@example.test")
        if has_chosen_before:
            change_preferences(person, {"palette": "north"})

        choose_at_once(person)

        mine = preferences_of(person)
        assert (mine.theme, mine.text_size) == ("dark", "larger")
