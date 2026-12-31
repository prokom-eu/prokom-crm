"""What the bar finds about customers (docs/22, step 1.10, KA 1)."""

import pytest
from pytest_django import DjangoAssertNumQueries

from apps.customers.application.commands import archive_customer
from apps.customers.tests.builders import ANNA, NIP, address_of, as_, boss, customer, merged, seller
from core.search.application.queries import search

pytestmark = pytest.mark.django_db


def found(text: str) -> list[tuple[str, str]]:
    return [(hit.title, hit.detail) for hit in search(boss(), text)]


@pytest.mark.parametrize(
    "text",
    [
        "halny",
        "hotelu halnego",
        "HALNYY",
        "zmyślona",
        "Anny Zmyslonej",
        "600 000 000",
        "600000000",
        "anna@przyklad.pl",
        NIP,
        "123-456-32-18",
        "PL 1234563218",
    ],
)
def test_customer_is_found_by_whatever_a_person_remembers(text: str) -> None:
    customer(person=ANNA, nip=NIP)
    customer("Karczma Watra")

    [(title, _)] = found(text)
    assert title == "Hotel Halny (przykład)"


def test_says_which_person_fits_and_where_the_customer_is() -> None:
    address_of(customer(person=ANNA))

    assert found("anna")[0][1] == "Anna Zmyślona, Rabka-Zdrój"
    assert found("halny")[0][1] == "Rabka-Zdrój"


def test_name_goes_before_a_person() -> None:
    customer(person=ANNA)
    customer("Zmyślona Sp. z o.o.")

    assert found("zmyślona")[0][0] == "Zmyślona Sp. z o.o."


def test_neither_an_archived_nor_a_merged_card_is_found() -> None:
    archive_customer(as_(boss()), customer_id=customer("Dawna Karczma").pk)

    kept = merged().target.name

    assert found("dawna") == []
    assert [title for title, _ in found("watra")] == [kept]


def test_customer_is_found_by_the_short_name() -> None:
    customer("Przedsiębiorstwo Zmyślone", short_name="PZM Rabka")

    assert [title for title, _ in found("pzm")] == ["Przedsiębiorstwo Zmyślone"]


def test_number_of_questions_does_not_grow(
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    anna = seller()
    for at in range(4):
        customer(f"Hotel {at}", person=ANNA)
    search(anna, "hotel")

    with django_assert_num_queries(6):
        assert len(search(anna, "hotel")) == 4
