"""The card and the list (step 1.1, KA 5 and 6)."""

from typing import Any

import pytest

from apps.customers.application.commands import add_address, add_person, archive_customer
from apps.customers.application.dto import AddressData, CustomerFilters, CustomerName, PersonData
from apps.customers.application.queries import PAGE, customer_card, customer_list
from apps.customers.domain.cards import AddressKind, CustomerKind, CustomerState
from apps.customers.tests.builders import (
    ANNA,
    BUSINESS,
    NIP,
    SHOPS,
    as_,
    boss,
    customer,
    seller,
)
from core.auth.tests.builders import staff
from core.permissions.application.records import RecordDeniedError

pytestmark = pytest.mark.django_db


def names(user: Any, **filters: Any) -> list[str]:
    return [row.name for row in customer_list(user, CustomerFilters(**filters)).rows]


def test_card_says_everything_with_the_main_person_first() -> None:
    anna = seller()
    added = customer("Hotel", nip=NIP, owner=anna, how_to_talk="Po 14", person=ANNA)
    add_person(as_(anna), customer_id=added.pk, person=PersonData(first_name="Jan", is_main=True))
    add_address(
        as_(anna),
        customer_id=added.pk,
        address=AddressData(kind=AddressKind.HEADQUARTERS, city="Rabka-Zdrój"),
    )

    shown = customer_card(anna, added.pk)

    assert (shown.id, shown.version, shown.nip, shown.how_to_talk) == (added.pk, 3, NIP, "Po 14")
    assert [person.first_name for person in shown.people] == ["Jan", "Anna"]
    assert [address.city for address in shown.addresses] == ["Rabka-Zdrój"]
    assert shown.owner_name == anna.full_name


def test_card_names_the_payer_only_to_those_who_may_see_it() -> None:
    anna = seller(BUSINESS)
    commune = customer("Gmina", SHOPS)
    school = customer("Szkoła", BUSINESS, payer=commune.pk, referred_by=commune.pk)

    assert customer_card(boss(), school.pk).payer == CustomerName(commune.pk, "Gmina")
    shown = customer_card(anna, school.pk)
    assert (shown.payer, shown.referred_by) == (None, None)


def test_customer_of_another_line_is_neither_on_the_list_nor_under_its_number() -> None:
    anna = seller(BUSINESS)
    foreign = customer("Sklep", SHOPS)
    customer("Hotel", BUSINESS)

    assert names(anna) == ["Hotel"]
    assert names(anna, line=SHOPS) == []
    assert names(anna, text="Sklep") == []
    with pytest.raises(RecordDeniedError):
        customer_card(anna, foreign.pk)
    assert names(boss()) == ["Hotel", "Sklep"]


def test_person_without_any_line_sees_nobody() -> None:
    customer()

    assert names(staff()) == []


@pytest.mark.parametrize(
    "text",
    [
        "halny",
        "HOTEL HA",
        "123-456",
        "1234563218",
        "600 000",
        "+48 600",
        "anna@przy",
        "Hotel Halny Sp. z o.o.",
    ],
)
def test_customer_is_found_by_the_name_the_nip_the_phone_or_the_email(text: str) -> None:
    customer("Hotel Halny", nip=NIP, person=ANNA)
    customer("Karczma Watra", nip="1111111111", person=PersonData(phone="799 000 111"))

    assert names(boss(), text=text) == ["Hotel Halny"]


@pytest.mark.parametrize("text", ["---", "sp. z o.o.", "12", "%", "_"])
def test_text_that_says_nothing_does_not_find_everybody(text: str) -> None:
    customer("Hotel Halny", nip=NIP, person=ANNA)

    assert names(boss(), text=text) == []


def test_filters() -> None:
    anna = seller()
    customer("Firma", owner=anna)
    customer("Osoba", kind=CustomerKind.PERSON)
    gone = customer("Dawny")
    archive_customer(as_(boss()), customer_id=gone.pk)

    assert names(boss()) == ["Firma", "Osoba"]
    assert names(boss(), kind=CustomerKind.PERSON) == ["Osoba"]
    assert names(boss(), owner_id=anna.pk) == ["Firma"]
    assert names(boss(), state=CustomerState.ARCHIVED) == ["Dawny"]


def test_city_comes_from_the_headquarters() -> None:
    added = customer("Hotel")
    for kind, city in ((AddressKind.DELIVERY, "Zakopane"), (AddressKind.HEADQUARTERS, "Rabka")):
        add_address(as_(boss()), customer_id=added.pk, address=AddressData(kind=kind, city=city))
    customer("Inny")

    rows = customer_list(boss(), CustomerFilters()).rows
    assert [(row.name, row.city) for row in rows] == [("Hotel", "Rabka"), ("Inny", "")]


def test_list_of_fifty_asks_the_database_as_often_as_a_short_one(
    django_assert_num_queries: Any,
) -> None:
    anna = seller()
    for number in range(PAGE + 1):
        customer(f"Klient {number:02}", person=PersonData(first_name=f"Osoba {number}"))

    # One for the lines of the person, one for the page.
    with django_assert_num_queries(2):
        page = customer_list(anna, CustomerFilters())
    assert (len(page.rows), page.has_more) == (PAGE, True)
    second = customer_list(anna, CustomerFilters(), page=2)
    assert ([row.name for row in second.rows], second.has_more) == ([f"Klient {PAGE}"], False)
