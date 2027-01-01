"""The card and the list (step 1.1, KA 5 and 6)."""

from typing import Any

import pytest

from apps.customers.application.commands import (
    add_address,
    add_person,
    archive_customer,
    merge_customers,
)
from apps.customers.application.dto import (
    AddressData,
    CustomerFilters,
    CustomerName,
    CustomerPage,
    PersonData,
)
from apps.customers.application.queries import (
    PAGE,
    customer_card,
    customer_list,
    customer_timeline,
    possible_owners,
)
from apps.customers.application.work import email_of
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
from core.dataclass.classes import DataClass
from core.domain.ids import new_id
from core.domain.lines import BusinessLine
from core.events.domain.actor import ActorKind
from core.events.models import Event
from core.permissions.application.records import RecordDeniedError
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


def last_of(page: CustomerPage) -> CustomerName:
    return CustomerName(page.rows[-1].id, page.rows[-1].name)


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
        "PL1234563218",
        "0048600000000",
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
    second = customer_list(anna, CustomerFilters(), after=last_of(page))
    assert ([row.name for row in second.rows], second.has_more) == ([f"Klient {PAGE}"], False)


def test_timeline_shows_the_newest_first_and_the_older_on_demand() -> None:
    added = customer(person=ANNA)
    for name in ("Ewa", "Jan"):
        add_person(as_(boss()), customer_id=added.pk, person=PersonData(first_name=name))

    newest, middle, oldest = customer_timeline(boss(), added.pk).events

    assert (newest.type, oldest.type) == ("customer.contact.added", "customer.created")
    assert (newest.actor_name, newest.actor_kind) == (boss().full_name, ActorKind.HUMAN)
    older = customer_timeline(boss(), added.pk, before=newest.id)
    assert (older.events, older.has_more) == ((middle, oldest), False)


def test_timeline_leaves_out_confidential_events() -> None:
    added = customer()
    values = Event.objects.values().get()
    Event.objects.create(**{**values, "id": new_id(), "data_class": DataClass.CONFIDENTIAL})

    assert len(customer_timeline(boss(), added.pk).events) == 1


def test_merged_cards_are_not_on_any_list() -> None:
    source, target = customer("Watra"), customer("Karczma Watra")
    merge_customers(as_(boss()), source_id=source.pk, target_id=target.pk)

    assert names(boss()) == ["Karczma Watra"]
    assert names(boss(), state=CustomerState.MERGED) == []


def test_card_added_between_two_pages_does_not_hide_or_repeat_another_one() -> None:
    for number in range(PAGE + 1):
        customer(f"Klient {number:02}")
    first = customer_list(boss(), CustomerFilters())
    customer("Aaa")

    second = customer_list(boss(), CustomerFilters(), after=last_of(first))

    assert [row.name for row in second.rows] == [f"Klient {PAGE}"]


def test_two_customers_of_one_name_are_on_the_list_one_after_another() -> None:
    first, second = sorted(customer("Jan Zmyślony", nip="").pk for _ in range(2))

    page = customer_list(boss(), CustomerFilters(), after=CustomerName(first, "Jan Zmyślony"))

    assert [row.id for row in page.rows] == [second]


def test_possible_owners_are_those_who_would_see_the_card() -> None:
    who, anna = boss(), seller(BUSINESS)
    seller(SHOPS, email="sklep@example.test", role=Role.SHOP)
    gone = seller(BUSINESS, email="dawna@example.test")
    gone.is_active = False
    gone.save()
    staff("bez-linii@example.test")

    owners = {one.id: one.lines for one in possible_owners(anna)}

    assert owners == {who.pk: tuple(BusinessLine), anna.pk: (BUSINESS,)}


def test_mail_goes_to_the_main_person_or_to_the_first_one_with_an_address() -> None:
    known = customer(person=PersonData(first_name="Jan", phone="600 000 001"))
    assert email_of(boss(), known.pk) == ""

    add_person(as_(boss()), customer_id=known.pk, person=ANNA)

    assert email_of(boss(), known.pk) == ANNA.email
    assert email_of(seller(SHOPS), known.pk) == ""
