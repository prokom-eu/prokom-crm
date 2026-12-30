"""One card of a customer: adding it and changing it (step 1.1, KA 1 and 4)."""

from collections.abc import Callable
from dataclasses import replace

import pytest

from apps.customers.application.commands import (
    add_address,
    add_person,
    archive_customer,
    assign_owner,
    change_address,
    change_person,
    create_customer,
    dismiss_duplicate,
    edit_customer,
    merge_customers,
    remove_address,
    undo_merge,
    withdraw_consent,
)
from apps.customers.application.dto import AddressData, CustomerFilters, PersonData
from apps.customers.application.errors import (
    CityMissingError,
    CustomerChangedError,
    CustomerClosedError,
    LineMissingError,
    NameMissingError,
    NothingChangedError,
    NotYourLineError,
    OwnerWithoutAccessError,
    PersonEmptyError,
    PointerHiddenError,
    PointsAtItselfError,
)
from apps.customers.application.queries import customer_card, customer_list
from apps.customers.domain.cards import AddressKind
from apps.customers.domain.identity import InvalidNipError
from apps.customers.models import Address, Contact, Customer
from apps.customers.permissions import CUSTOMERS_EDIT
from apps.customers.tests.builders import (
    ANNA,
    BUSINESS,
    NIP,
    SHOPS,
    address_of,
    as_,
    boss,
    card,
    change,
    customer,
    on_screen,
    seller,
)
from core.actions.application.context import Context
from core.auth.tests.builders import CLOCK
from core.domain.ids import new_id
from core.domain.lines import BusinessLine
from core.events.models import Event
from core.permissions.application.records import RecordDeniedError
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


def test_card_is_added_with_the_first_person() -> None:
    anna = seller()

    added = create_customer(
        as_(anna), card=card("  Hotel   Halny ", nip="123-456-32-18"), owner_id=anna.pk, person=ANNA
    )

    saved = Customer.objects.get(pk=added)
    assert (saved.name, saved.nip, saved.owner, saved.lines) == (
        "Hotel Halny",
        NIP,
        anna,
        ["BIZNES"],
    )
    person = saved.contacts.get()
    assert (person.phone, person.is_main) == ("+48600000000", True)
    event = Event.objects.get(type="customer.created")
    assert event.customer_id == added


def test_wrong_nip_is_refused_and_nothing_is_saved() -> None:
    anna = seller()

    with pytest.raises(InvalidNipError):
        create_customer(as_(anna), card=card(nip="1234563219"), owner_id=anna.pk)

    assert not Customer.objects.exists()


def test_card_needs_a_name_and_a_line() -> None:
    with pytest.raises(NameMissingError):
        customer("  ")
    with pytest.raises(LineMissingError):
        create_customer(as_(boss()), card=replace(card(), lines=()), owner_id=boss().pk)


def test_nobody_adds_a_card_that_they_could_not_open() -> None:
    anna = seller(BUSINESS)

    with pytest.raises(NotYourLineError):
        create_customer(as_(anna), card=card("Sklep", SHOPS), owner_id=boss().pk)


def test_owner_of_a_card_can_open_it() -> None:
    stranger = seller(SHOPS, email="kuba@example.test")
    counter = seller(BUSINESS, email="lada@example.test", role=Role.SHOP)
    gone = seller(BUSINESS, email="dawny@example.test")
    gone.is_active = False
    gone.save()
    added = customer()

    for unfit in (stranger.pk, counter.pk, gone.pk, new_id()):
        with pytest.raises(OwnerWithoutAccessError):
            create_customer(as_(boss()), card=card("Inny"), owner_id=unfit)
        with pytest.raises(OwnerWithoutAccessError):
            assign_owner(as_(boss()), customer_id=added.pk, owner_id=unfit)

    assert Customer.objects.count() == 1
    assert Customer.objects.get().owner == boss()


def test_edit_names_the_changed_fields_in_the_log_without_their_values() -> None:
    added = customer("Hotel Halny", nip=NIP)

    edit_customer(
        as_(boss()),
        customer_id=added.pk,
        version=1,
        card=card("Hotel Halny Nowy", nip=NIP, how_to_talk="Dzwonić po 14"),
    )

    saved = Customer.objects.get()
    assert (saved.name, saved.version) == ("Hotel Halny Nowy", 2)
    event = Event.objects.get(type="customer.changed")
    assert event.payload == {"data": {"fields": ["how_to_talk", "name"]}}


def test_second_person_with_the_old_card_does_not_undo_the_work_of_the_first() -> None:
    added = customer()
    edit_customer(as_(boss()), customer_id=added.pk, version=1, card=card("Pierwsza zmiana"))

    with pytest.raises(CustomerChangedError):
        edit_customer(as_(boss()), customer_id=added.pk, version=1, card=card("Druga zmiana"))

    assert Customer.objects.get().name == "Pierwsza zmiana"


def test_saving_without_a_change_leaves_no_trace() -> None:
    added = customer()
    with pytest.raises(NothingChangedError):
        edit_customer(as_(boss()), customer_id=added.pk, version=1, card=card())
    with pytest.raises(NothingChangedError):
        assign_owner(as_(boss()), customer_id=added.pk, owner_id=boss().pk)

    assert Customer.objects.get().version == 1
    assert Event.objects.count() == 1


def test_person_of_one_line_cannot_take_the_card_from_another() -> None:
    anna = seller(BUSINESS)
    added = customer("Hotel", BUSINESS, SHOPS)

    with pytest.raises(NotYourLineError):
        edit_customer(as_(anna), customer_id=added.pk, version=1, card=card("Hotel", BUSINESS))
    edit_customer(
        as_(anna),
        customer_id=added.pk,
        version=1,
        card=card("Hotel", BUSINESS, SHOPS, BusinessLine.INSTALLATIONS),
    )

    assert Customer.objects.get().lines == ["BIZNES", "INSTALACJE", "SKLEPY"]


def test_card_does_not_leave_the_lines_of_its_owner() -> None:
    anna = seller(BUSINESS)
    added = customer("Hotel", BUSINESS, SHOPS, owner=anna)

    with pytest.raises(OwnerWithoutAccessError):
        edit_customer(as_(boss()), customer_id=added.pk, version=1, card=card("Hotel", SHOPS))


def test_school_points_at_the_commune_that_pays() -> None:
    commune, school = customer("Gmina", nip=NIP), customer("Szkoła")

    edit_customer(
        as_(boss()), customer_id=school.pk, version=1, card=card("Szkoła", payer=commune.pk)
    )

    school.refresh_from_db()
    assert school.payer == commune
    for wrong, error in ((school.pk, PointsAtItselfError), (new_id(), RecordDeniedError)):
        with pytest.raises(error):
            edit_customer(
                as_(boss()), customer_id=school.pk, version=2, card=card("Szkoła", payer=wrong)
            )


def test_owner_changes_with_a_trace_of_both() -> None:
    anna = seller()
    added = customer()

    assign_owner(as_(boss()), customer_id=added.pk, owner_id=anna.pk)

    event = Event.objects.get(type="customer.assigned")
    assert event.payload == {
        "before": {"owner_id": str(boss().pk)},
        "after": {"owner_id": str(anna.pk)},
    }


def test_archived_card_stays_and_does_not_change_any_more() -> None:
    added = customer(person=ANNA)
    person = added.contacts.get()

    archive_customer(as_(boss()), customer_id=added.pk)

    ctx = as_(boss())
    with pytest.raises(CustomerClosedError):
        edit_customer(ctx, customer_id=added.pk, version=2, card=card("Inny"))
    with pytest.raises(CustomerClosedError):
        add_person(ctx, customer_id=added.pk, person=ANNA)
    with pytest.raises(CustomerClosedError):
        change_person(ctx, **on_screen(person), person=ANNA)
    with pytest.raises(CustomerClosedError):
        archive_customer(ctx, customer_id=added.pk)


def test_one_person_is_the_main_one() -> None:
    added = customer(person=ANNA)
    ctx = as_(boss())

    second = add_person(
        ctx, customer_id=added.pk, person=PersonData(first_name="Jan", is_main=True)
    )

    assert [
        str(pk) for pk in Contact.objects.filter(is_main=True).values_list("pk", flat=True)
    ] == [str(second)]
    assert Customer.objects.get().version == 2


def test_person_can_be_corrected() -> None:
    person = customer(person=ANNA).contacts.get()

    change(person, replace(ANNA, phone="601 000 000", is_main=True))

    person.refresh_from_db()
    assert person.phone == "+48601000000"
    assert Event.objects.get(type="customer.contact.changed").payload == {
        "data": {"fields": ["phone"], "ended_consents": []}
    }
    with pytest.raises(NothingChangedError):
        change(person, replace(ANNA, phone="601000000", is_main=True))


def test_last_main_person_stays_the_main_one() -> None:
    person = customer(person=ANNA).contacts.get()

    change(person, replace(ANNA, role="właścicielka"))

    person.refresh_from_db()
    assert person.is_main


def test_empty_person_and_address_without_a_city_are_refused() -> None:
    added = customer()

    with pytest.raises(PersonEmptyError):
        add_person(as_(boss()), customer_id=added.pk, person=PersonData(role="kierownik"))
    with pytest.raises(CityMissingError):
        add_address(
            as_(boss()),
            customer_id=added.pk,
            address=AddressData(kind=AddressKind.DELIVERY, city=" "),
        )
    assert not Address.objects.exists()


def test_personal_data_never_shows_in_texts_that_reach_the_logs() -> None:
    added = customer("Jan Zmyślony", person=ANNA)

    shown = customer_card(boss(), added.pk)
    rows = customer_list(boss(), CustomerFilters(text="Zmyślon"))
    texts = (
        f"{added!r} {added.contacts.get()!r} {card('Jan Zmyślony', nip=NIP)!r} {shown!r} {rows!r}"
    )

    # why: the whole number, because a random id may contain a few of its digits.
    for secret in ("Zmyślon", "600000000", ANNA.phone, "przyklad.pl", NIP):
        assert secret not in texts


@pytest.mark.parametrize(
    "act",
    [
        lambda ctx: archive_customer(ctx, customer_id=new_id()),
        lambda ctx: change_person(
            ctx, contact_id=new_id(), customer_id=new_id(), version=1, person=ANNA
        ),
        lambda ctx: withdraw_consent(ctx, consent_id=new_id()),
        lambda ctx: undo_merge(ctx, merge_id=new_id()),
        lambda ctx: dismiss_duplicate(ctx, pair_id=new_id()),
    ],
    ids=["card", "person", "consent", "merge", "pair"],
)
def test_what_does_not_exist_looks_like_what_is_not_yours(act: Callable[[Context], None]) -> None:
    with pytest.raises(RecordDeniedError):
        act(as_(boss()))


def test_automation_adds_a_card_for_a_customer_of_any_line() -> None:
    """The import has no lines of its own, but what it points at has to exist."""
    commune = customer("Gmina")
    ctx = Context.for_service(
        "customers.import", granted={CUSTOMERS_EDIT}, clock=CLOCK, idempotency_key="k1"
    )

    added = create_customer(ctx, card=card("Szkoła", SHOPS, payer=commune.pk), owner_id=boss().pk)

    assert Customer.objects.get(pk=added).payer == commune
    with pytest.raises(RecordDeniedError):
        edit_customer(ctx, customer_id=added, version=1, card=card("Szkoła", payer=new_id()))


def test_saving_a_card_does_not_lose_the_payer_that_the_person_cannot_see() -> None:
    """The card shows a hidden customer as none, and the screen sends back what it shows."""
    anna = seller(BUSINESS)
    commune = customer("Gmina", SHOPS)
    school = customer("Szkoła", payer=commune.pk, referred_by=commune.pk)

    edit_customer(as_(anna), customer_id=school.pk, version=1, card=card("Szkoła nr 1"))

    school.refresh_from_db()
    assert (school.payer, school.referred_by) == (commune, commune)
    assert Event.objects.get(type="customer.changed").payload == {"data": {"fields": ["name"]}}

    edit_customer(as_(boss()), customer_id=school.pk, version=2, card=card("Szkoła nr 1"))
    school.refresh_from_db()
    assert (school.payer, school.referred_by) == (None, None)


def test_payer_that_has_been_merged_does_not_change_by_itself() -> None:
    commune, copy = customer("Gmina"), customer("GMINA")
    school = customer("Szkoła", payer=copy.pk)
    merge_customers(as_(boss()), source_id=copy.pk, target_id=commune.pk)

    with pytest.raises(NothingChangedError):
        edit_customer(
            as_(boss()), customer_id=school.pk, version=1, card=card("Szkoła", payer=commune.pk)
        )
    with pytest.raises(PointsAtItselfError):
        edit_customer(
            as_(boss()), customer_id=commune.pk, version=2, card=card("Gmina", payer=copy.pk)
        )


def test_history_says_who_opened_the_card_to_another_line() -> None:
    added = customer("Hotel")

    edit_customer(as_(boss()), customer_id=added.pk, version=1, card=card("Hotel", BUSINESS, SHOPS))

    assert Event.objects.get(type="customer.changed").payload == {
        "before": {"lines": ["BIZNES"]},
        "after": {"lines": ["BIZNES", "SKLEPY"]},
        "data": {"fields": ["lines"]},
    }


def test_only_main_person_stays_the_main_one_without_a_false_trace() -> None:
    person = customer(person=ANNA).contacts.get()

    with pytest.raises(NothingChangedError):
        change(person, ANNA)


def test_nobody_replaces_a_payer_that_they_cannot_see() -> None:
    anna = seller(BUSINESS)
    commune, mine = customer("Gmina", SHOPS), customer("Hotel")
    school = customer("Szkoła", payer=commune.pk, referred_by=commune.pk)

    for field in ("payer", "referred_by"):
        with pytest.raises(PointerHiddenError):
            edit_customer(
                as_(anna),
                customer_id=school.pk,
                version=1,
                card=card("Szkoła", **{field: mine.pk}),
            )


def test_old_screen_does_not_bring_an_old_phone_back() -> None:
    person = customer(person=ANNA).contacts.get()
    change(person, replace(ANNA, phone="600 000 002"))

    with pytest.raises(CustomerChangedError):
        change_person(as_(boss()), **on_screen(person), person=replace(ANNA, role="szef"))

    person.refresh_from_db()
    assert person.phone == "+48600000002"


def test_line_may_be_added_to_the_card_of_somebody_who_left() -> None:
    gone = seller()
    added = customer("Hotel", owner=gone)
    gone.is_active = False
    gone.save()

    edit_customer(as_(boss()), customer_id=added.pk, version=1, card=card("Hotel", BUSINESS, SHOPS))
    with pytest.raises(OwnerWithoutAccessError):
        edit_customer(as_(boss()), customer_id=added.pk, version=2, card=card("Hotel", SHOPS))


@pytest.mark.parametrize("act", [change_address, remove_address])
def test_address_from_an_old_screen_or_another_card_stays(act: Callable[..., None]) -> None:
    hotel, inn = customer(), customer("Karczma Watra")
    place = address_of(hotel)
    more = (
        {"address": AddressData(kind=AddressKind.DELIVERY, city="Zakopane")}
        if act is change_address
        else {}
    )

    for card_id, version in ((hotel.pk, 7), (inn.pk, 1)):
        with pytest.raises(CustomerChangedError):
            act(as_(boss()), address_id=place.pk, customer_id=card_id, version=version, **more)

    assert Address.objects.get().city == "Rabka-Zdrój"


def test_address_saved_without_a_change_or_without_a_city_is_refused() -> None:
    place = address_of(customer())
    same = AddressData(kind=AddressKind.DELIVERY, street="Zmyślona 1", city=" Rabka-Zdrój ")

    for address, error in ((same, NothingChangedError), (replace(same, city=""), CityMissingError)):
        with pytest.raises(error):
            change_address(
                as_(boss()),
                address_id=place.pk,
                customer_id=place.customer_id,
                version=1,
                address=address,
            )


def test_address_leaves_no_trace_of_itself_in_the_log() -> None:
    place = address_of(customer())
    on_card = {"address_id": place.pk, "customer_id": place.customer_id}
    moved = AddressData(kind=AddressKind.DELIVERY, street="Próbna 2", city="Zakopane")

    change_address(as_(boss()), **on_card, version=1, address=moved)
    remove_address(as_(boss()), **on_card, version=2)

    changed = Event.objects.get(type="customer.address.changed")
    removed = Event.objects.get(type="customer.address.removed")
    assert changed.payload["data"] == {"fields": ["street", "city"]}
    assert removed.payload["data"] == {"kind": "DELIVERY"}
    for secret in ("Zmyślona", "Rabka", "Próbna", "Zakopane"):
        assert secret not in f"{changed.payload}{removed.payload}"
