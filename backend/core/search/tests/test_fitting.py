"""A name is found although somebody mistyped it or left Polish letters out (step 1.10, KA 1)."""

import pytest

from core.auth.models import StaffUser
from core.auth.tests.builders import staff
from core.search.application.fitting import fitting

pytestmark = pytest.mark.django_db
NAMES = ("Karczma Watra", "Zajazd Luboń", "Szkoła Żółta Łąka", "Rolety-Testowe", "Hotel Halny")


def found(text: str) -> list[str]:
    for at, name in enumerate(NAMES):
        staff(f"{at}@example.test", full_name=name)
    fit = fitting(StaffUser.objects.all(), "full_name", text)
    return [one.full_name for one in fit]


@pytest.mark.parametrize(
    ("text", "name"),
    [
        ("watra", "Karczma Watra"),
        ("watar", "Karczma Watra"),
        ("karzma watra", "Karczma Watra"),
        ("watra karczma", "Karczma Watra"),
        ("Karczmy Watra", "Karczma Watra"),
        ("lubon", "Zajazd Luboń"),
        ("ZAJAZDU LUBOŃ", "Zajazd Luboń"),
        ("zolta laka", "Szkoła Żółta Łąka"),
        ("łąka", "Szkoła Żółta Łąka"),
        ("testowe", "Rolety-Testowe"),
        ("rolety testowe", "Rolety-Testowe"),
        ("halnego", "Hotel Halny"),
        ("tel", "Hotel Halny"),
    ],
)
def test_finds_despite(text: str, name: str) -> None:
    assert found(text) == [name]


@pytest.mark.parametrize("text", ["rolnik", "karczma halny", "qwerty", "?!", "%", "_"])
def test_does_not_find_something_else(text: str) -> None:
    assert found(text) == []


def test_the_best_one_is_first() -> None:
    for at, name in enumerate(("Watrak", "Watra Nowa", "Watara")):
        staff(f"x{at}@example.test", full_name=name)

    names = found("watra")

    assert set(names[:2]) == {"Karczma Watra", "Watra Nowa"}
    assert set(names[2:]) == {"Watrak", "Watara"}


def test_a_pasted_letter_does_not_ask_about_every_word() -> None:
    query = fitting(StaffUser.objects.all(), "full_name", "slowo " * 100).query

    assert str(query).count("WORD_SIMILARITY") < 20
