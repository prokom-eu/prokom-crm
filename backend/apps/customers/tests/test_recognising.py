"""Whose number is it: a draft from the phone names a customer without anybody typing the name."""

import pytest

from apps.customers.application.commands import archive_customer, merge_customers
from apps.customers.application.recognising import recognise
from apps.customers.domain.recognising import Numbers, numbers_in
from core.auth.tests.builders import staff
from core.modules.tests.builders import turn
from core.permissions.roles import Role
from tests.company import ANNA, MARIA, NIP, as_, boss, customer, seller


@pytest.mark.parametrize(
    ("text", "nips", "phones"),
    [
        ("600 000 000", (), ("+48600000000",)),
        ("oddzwonić +48 600-000-000, pilne", (), ("+48600000000",)),
        ("0048600000000", (), ("+48600000000",)),
        ("tel. 18 000 00 01 i 600000002", (), ("+48180000001", "+48600000002")),
        ("NIP 123-456-32-18", (NIP,), ()),
        ("PL1234563218 600 000 000", (NIP,), ("+48600000000",)),
        ("600 000 000 123-456-32-18", (NIP,), ("+48600000000",)),
        ("600 000 000, 600-000-000", (), ("+48600000000",)),
        # Copied from a page, with spaces that do not break.
        ("600\u00a0000\u00a0000", (), ("+48600000000",)),
        ("+420 777 000 111 2 kamery", (), ("+420777000111",)),
        ("+420 777 000 111 600 000 000", (), ("+420777000111", "+48600000000")),
        ("+49 171 0000000 20 kamer", (), ("+491710000000",)),
        ("+4817 000 00 03, 48 600 000 000", (), ("+48170000003", "+48600000000")),
        ("600 000 000 3 kamery", (), ("+48600000000",)),
        # A digit is missing, and the next word does not lend one.
        ("600 000 00 3 kamery", (), ()),
        ("600 000 00\n3 kamery", (), ()),
        ("15.01.2027 8:00", (), ()),
        # One digit wrong: not a number of any company.
        ("NIP 123-456-32-19", (), ()),
        ("12 kamer do 15.01.2027, budżet 8 000 zł", (), ()),
        ("", (), ()),
    ],
)
def test_numbers_are_found_among_other_words(
    text: str, nips: tuple[str, ...], phones: tuple[str, ...]
) -> None:
    assert numbers_in(text) == Numbers(nips, phones)


def test_two_texts_never_make_one_number() -> None:
    assert numbers_in("600 000 00", "3 kamery") == Numbers()


def test_pasted_sheet_full_of_digits_gives_a_short_answer() -> None:
    sheet = " ".join(f"600{number:06}" for number in range(500))

    assert len(numbers_in(sheet).phones) == 20


@pytest.mark.django_db
def test_customer_is_recognised_by_the_phone_of_a_person_or_by_the_nip() -> None:
    hotel = customer(person=ANNA)
    school = customer("Szkoła (przykład)", nip=NIP)

    by_phone, by_nip, by_nothing = recognise(
        seller(), [("Dzwoniła", "600000000"), ("FV na 1234563218",), ("Klient z targów",)]
    )

    assert [one.id for one in by_phone.customers] == [hotel.pk]
    assert [one.name for one in by_nip.customers] == [school.name]
    assert by_nothing.customers == ()


@pytest.mark.django_db
def test_every_customer_with_this_number_is_named_so_a_person_decides() -> None:
    first = customer("Hotel Halny (przykład)", person=ANNA)
    second = customer("Willa Zmyślona", person=ANNA)

    [found] = recognise(seller(), [("600 000 000",)])

    assert [one.id for one in found.customers] == [first.pk, second.pk]


@pytest.mark.django_db
def test_only_the_card_that_stayed_is_named_and_an_archived_one_is_not() -> None:
    archive_customer(as_(boss()), customer_id=customer("Dawny klient", person=MARIA).pk)
    source, target = customer("Szkoła", nip=NIP), customer("Szkoła Podstawowa", nip=NIP)
    merge_customers(as_(boss()), source_id=source.pk, target_id=target.pk)

    archived, merged = recognise(boss(), [("600 000 002",), (NIP,)])

    assert archived.customers == ()
    assert [one.id for one in merged.customers] == [target.pk]


@pytest.mark.django_db
def test_person_without_customers_learns_only_what_they_have_written() -> None:
    customer(person=ANNA)

    [found] = recognise(staff(role=Role.SHOP), [("600 000 000",)])

    assert found.numbers == Numbers((), ("+48600000000",))
    assert found.customers == ()


@pytest.mark.django_db
def test_customers_that_are_turned_off_are_not_named_by_a_side_door() -> None:
    customer(person=ANNA)
    turn("customers", on=False)

    [found] = recognise(boss(), [("600 000 000",)])

    assert found.customers == ()
