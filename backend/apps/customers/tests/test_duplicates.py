"""Two cards of one customer are a question, never an error (step 1.1, KA 2)."""

import pytest

from apps.customers.application.commands import archive_customer, change_person, edit_customer
from apps.customers.application.dto import PersonData
from apps.customers.application.queries import duplicates_to_decide
from apps.customers.domain.cards import CustomerKind
from apps.customers.models import Customer, DuplicateCandidate
from apps.customers.tests.builders import (
    ANNA,
    BUSINESS,
    NIP,
    OTHER_NIP,
    SHOPS,
    as_,
    boss,
    card,
    customer,
    seller,
)

pytestmark = pytest.mark.django_db


def reasons() -> list[list[str]]:
    return [pair.reasons for pair in DuplicateCandidate.objects.order_by("id")]


@pytest.mark.parametrize(
    ("first", "second", "why"),
    [
        ({"nip": NIP}, {"nip": "123-456-32-18"}, ["NIP"]),
        (
            {"person": PersonData(phone="600 000 000")},
            {"person": PersonData(phone="+48600000000")},
            ["PHONE"],
        ),
        (
            {"person": PersonData(email="Biuro@przyklad.pl")},
            {"person": PersonData(email="biuro@przyklad.pl")},
            ["EMAIL"],
        ),
        ({"person": ANNA, "nip": NIP}, {"person": ANNA, "nip": NIP}, ["EMAIL", "NIP", "PHONE"]),
    ],
)
def test_second_customer_with_the_same_number_is_added_and_asked_about(
    first: dict[str, object], second: dict[str, object], why: list[str]
) -> None:
    customer("Karczma Watra", **first)  # type: ignore[arg-type]  # why: fields from the table
    customer("Watra Maria W.", **second)  # type: ignore[arg-type]  # why: as above

    assert Customer.objects.count() == 2
    assert reasons() == [why]


def test_same_name_written_in_another_way_is_asked_about() -> None:
    customer("Hotel Halny Sp. z o.o.")
    customer("HOTEL HALNY")

    assert reasons() == [["NAME"]]


def test_two_people_with_one_name_are_two_people() -> None:
    customer("Jan Zmyślony", kind=CustomerKind.PERSON)
    customer("Jan Zmyślony", kind=CustomerKind.PERSON)
    customer("Jan Zmyślony", kind=CustomerKind.COMPANY)

    assert reasons() == []


def test_different_customers_are_not_on_the_list() -> None:
    customer("Karczma Watra", nip=NIP, person=PersonData(phone="600 000 000"))
    customer("Hotel Halny", nip=OTHER_NIP, person=PersonData(phone="601 000 000"))
    customer("Bez danych")
    customer("Także bez danych")

    assert reasons() == []


def test_pair_is_on_the_list_once_and_leaves_it_when_the_typo_is_gone() -> None:
    customer("Karczma Watra", nip=NIP)
    second = customer("Hotel Halny", nip=NIP, person=PersonData(phone="600 000 000"))
    customer("Trzeci", person=PersonData(phone="600 000 000"))
    assert reasons() == [["NIP"], ["PHONE"]]

    edit_customer(
        as_(boss()), customer_id=second.pk, version=1, card=card("Hotel Halny", nip=OTHER_NIP)
    )
    assert reasons() == [["PHONE"]]

    change_person(
        as_(boss()), contact_id=second.contacts.get().pk, person=PersonData(phone="601 000 000")
    )
    assert reasons() == []


def test_archived_card_does_not_ask() -> None:
    first = customer("Karczma Watra", nip=NIP)
    customer("Watra Maria W.", nip=NIP)
    assert len(duplicates_to_decide(boss())) == 1

    archive_customer(as_(boss()), customer_id=first.pk)
    customer("Trzecia Watra", nip=NIP)

    names = [(pair.first.name, pair.second.name) for pair in duplicates_to_decide(boss())]
    assert names == [("Watra Maria W.", "Trzecia Watra")]


def test_list_does_not_give_away_a_customer_of_another_line() -> None:
    anna = seller(BUSINESS)
    customer("Karczma Watra", SHOPS, nip=NIP)
    customer("Watra Maria W.", BUSINESS, nip=NIP)

    assert duplicates_to_decide(anna) == []
    assert len(duplicates_to_decide(boss())) == 1
