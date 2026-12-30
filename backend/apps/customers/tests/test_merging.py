"""Two cards become one and back (step 1.1, KA 3)."""

import pytest

from apps.customers.application.commands import (
    add_address,
    add_person,
    change_person,
    create_customer,
    dismiss_duplicate,
    edit_customer,
    merge_customers,
    undo_merge,
)
from apps.customers.application.dto import AddressData, CustomerName, PersonData, UndoableMerge
from apps.customers.application.errors import (
    CustomerChangedError,
    CustomerClosedError,
    DuplicateDecidedError,
    MergeCannotBeUndoneError,
    OwnerWithoutAccessError,
    SameCardError,
)
from apps.customers.application.queries import (
    customer_card,
    customer_timeline,
    duplicates_to_decide,
)
from apps.customers.domain.cards import AddressKind, ExternalSystem
from apps.customers.models import Contact, Customer, CustomerMerge, DuplicateCandidate, ExternalRef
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
from core.events.models import Event
from core.permissions.application.records import RecordDeniedError

pytestmark = pytest.mark.django_db


def merge(source: Customer, target: Customer, *taken: str) -> CustomerMerge:
    pk = merge_customers(as_(boss()), source_id=source.pk, target_id=target.pk, taken=taken)
    return CustomerMerge.objects.get(pk=pk)


def undo(merged: CustomerMerge) -> None:
    undo_merge(as_(boss()), merge_id=merged.pk)


def everything() -> list[object]:
    """Both cards with all that belongs to them, without the counter of changes."""
    cards = Customer.objects.order_by("id")
    return [
        (
            {key: value for key, value in vars(one).items() if key not in {"_state", "version"}},
            sorted(one.contacts.values_list("pk", "is_main")),
            sorted(one.addresses.values_list("pk", flat=True)),
            sorted(one.external_refs.values_list("pk", flat=True)),
        )
        for one in cards
    ]


@pytest.fixture
def pair() -> tuple[Customer, Customer]:
    """The one from Subiekt goes into the one from the CRM."""
    source = customer("KARCZMA WATRA MARIA W.", SHOPS, nip=NIP, person=ANNA)
    target = customer(
        "Karczma Watra",
        BUSINESS,
        person=PersonData(first_name="Maria"),
        owner=seller(BUSINESS, SHOPS, email="maria@example.test"),
    )
    add_address(
        as_(boss()),
        customer_id=source.pk,
        address=AddressData(kind=AddressKind.HEADQUARTERS, city="Rabka-Zdrój"),
    )
    ExternalRef.objects.create(customer=source, system=ExternalSystem.SUBIEKT, external_id="17")
    return source, target


def test_everything_moves_and_the_old_card_leads_to_the_new_one(
    pair: tuple[Customer, Customer],
) -> None:
    source, target = pair

    merge(source, target)

    shown = customer_card(boss(), source.pk)
    assert (shown.id, shown.name, shown.nip) == (target.pk, "Karczma Watra", NIP)
    assert shown.lines == (BUSINESS, SHOPS)
    assert [(person.first_name, person.is_main) for person in shown.people] == [
        ("Maria", True),
        ("Anna", False),
    ]
    assert [address.city for address in shown.addresses] == ["Rabka-Zdrój"]
    assert ExternalRef.objects.get().customer == target
    happened = [
        (event.type, event.subject_id) for event in customer_timeline(boss(), target.pk).events
    ]
    assert happened[0] == ("customer.merged", target.pk)
    assert ("customer.created", source.pk) in happened
    assert ("customer.created", target.pk) in happened


def test_undoing_gives_back_both_cards_as_they_were(pair: tuple[Customer, Customer]) -> None:
    before = everything()

    merged = merge(*pair, "name", "owner_id")
    assert everything() != before
    undo(merged)

    assert everything() == before
    assert customer_card(boss(), pair[0].pk).id == pair[0].pk
    with pytest.raises(MergeCannotBeUndoneError):
        undo(merged)


def test_merge_stays_after_the_next_change_of_the_card(pair: tuple[Customer, Customer]) -> None:
    source, target = pair
    merged = merge(source, target)
    add_person(as_(boss()), customer_id=target.pk, person=PersonData(first_name="Nowy"))

    with pytest.raises(MergeCannotBeUndoneError):
        undo(merged)

    assert customer_card(boss(), source.pk).id == target.pk


def test_person_chooses_what_stays(pair: tuple[Customer, Customer]) -> None:
    source, target = pair

    merge(source, target, "name")

    shown = customer_card(boss(), target.pk)
    assert shown.name == "KARCZMA WATRA MARIA W."
    with pytest.raises(ValueError, match="unknown field"):
        merge_customers(as_(boss()), source_id=target.pk, target_id=source.pk, taken=("state",))


def test_card_merged_twice_leads_to_the_last_one(pair: tuple[Customer, Customer]) -> None:
    source, target = pair
    last = customer("Karczma Watra Nowa")
    merge(source, target)
    merge(target, last)

    assert customer_card(boss(), source.pk).id == last.pk
    created = [
        event.subject_id
        for event in customer_timeline(boss(), last.pk).events
        if event.type == "customer.created"
    ]
    assert set(created) == {source.pk, target.pk, last.pk}


def test_card_does_not_pay_for_itself_after_merging() -> None:
    commune = customer("Gmina")
    school = customer("Szkoła", payer=commune.pk, referred_by=commune.pk)

    merged = merge(commune, school)

    school.refresh_from_db()
    assert (school.payer, school.referred_by) == (None, None)
    undo(merged)
    school.refresh_from_db()
    assert (school.payer, school.referred_by) == (commune, commune)


def test_payer_that_has_been_merged_is_shown_as_the_card_that_stayed() -> None:
    commune, copy = customer("Gmina"), customer("GMINA")
    school = customer("Szkoła", payer=copy.pk)

    merge(copy, commune)

    payer = customer_card(boss(), school.pk).payer
    assert payer
    assert payer.id == commune.pk


def test_merged_card_does_not_change_and_does_not_merge_again(
    pair: tuple[Customer, Customer],
) -> None:
    source, target = pair
    merge(source, target)

    with pytest.raises(CustomerClosedError):
        edit_customer(as_(boss()), customer_id=source.pk, version=3, card=card("Inny"))
    with pytest.raises(CustomerClosedError):
        merge(source, target)
    with pytest.raises(SameCardError):
        merge(target, target)


def test_nobody_merges_a_card_that_they_may_not_see() -> None:
    anna = seller(BUSINESS)
    mine, foreign = customer("Hotel", BUSINESS), customer("Sklep", SHOPS)

    for source, target in ((mine, foreign), (foreign, mine)):
        with pytest.raises(RecordDeniedError):
            merge_customers(as_(anna), source_id=source.pk, target_id=target.pk)

    assert not CustomerMerge.objects.exists()


def test_question_about_a_pair_ends_with_a_decision_and_returns_after_undoing() -> None:
    first, second = customer("Karczma Watra", nip=NIP), customer("Watra", nip=NIP)
    assert len(duplicates_to_decide(boss()).pairs) == 1

    merged = merge(first, second)
    assert DuplicateCandidate.objects.get().decision == "SAME"
    assert duplicates_to_decide(boss()).pairs == ()

    undo(merged)
    assert DuplicateCandidate.objects.get().decision == ""
    assert len(duplicates_to_decide(boss()).pairs) == 1


def test_different_companies_are_never_asked_about_again() -> None:
    first = customer("Szkoła nr 1", nip=NIP)
    customer("Szkoła nr 2", nip=NIP)
    question = duplicates_to_decide(boss()).pairs[0]

    dismiss_duplicate(as_(boss()), pair_id=question.id)
    edit_customer(as_(boss()), customer_id=first.pk, version=1, card=card("Szkoła nr 1a", nip=NIP))

    assert duplicates_to_decide(boss()).pairs == ()
    assert DuplicateCandidate.objects.get().decision == "SEPARATE"
    with pytest.raises(DuplicateDecidedError):
        dismiss_duplicate(as_(boss()), pair_id=question.id)


def test_pair_with_a_foreign_card_cannot_be_decided() -> None:
    anna = seller(BUSINESS)
    customer("Hotel", BUSINESS, nip=NIP)
    customer("Sklep", SHOPS, nip=NIP)
    pair_id = DuplicateCandidate.objects.get().pk

    with pytest.raises(RecordDeniedError):
        dismiss_duplicate(as_(anna), pair_id=pair_id)


def test_repeated_click_merges_once(pair: tuple[Customer, Customer]) -> None:
    source, target = pair
    ctx = as_(boss(), key="one click")

    first = merge_customers(ctx, source_id=source.pk, target_id=target.pk)
    second = merge_customers(ctx, source_id=source.pk, target_id=target.pk)

    assert first == second
    assert Contact.objects.filter(customer=target).count() == 2
    assert create_customer(as_(boss()), card=card("Nowa"), owner_id=boss().pk)


def test_undoing_the_last_merge_opens_the_one_before(pair: tuple[Customer, Customer]) -> None:
    source, target = pair
    first = merge(source, target)
    last = merge(target, customer("Karczma Watra Nowa"))
    before = everything()

    undo(last)
    undo(first)

    assert customer_card(boss(), source.pk).id == source.pk
    assert customer_card(boss(), target.pk).id == target.pk
    assert everything() != before


def test_merge_into_a_card_that_took_another_one_can_be_undone_in_turn() -> None:
    target = customer("Karczma Watra")
    first, second = (merge(customer(name), target) for name in ("Watra A", "Watra B"))

    with pytest.raises(MergeCannotBeUndoneError):
        undo(first)
    undo(second)
    undo(first)

    assert not CustomerMerge.objects.filter(undone_at=None).exists()


def test_empty_field_of_the_old_card_takes_nothing_away() -> None:
    source, target = customer("Watra"), customer("Karczma Watra", nip=NIP)

    merge(source, target, "nip")

    assert customer_card(boss(), target.pk).nip == NIP


def test_owner_who_left_does_not_get_the_card_by_merging() -> None:
    gone = seller(BUSINESS, email="dawny@example.test")
    source, target = customer("Watra", owner=gone), customer("Karczma Watra")
    gone.is_active = False
    gone.save()

    with pytest.raises(OwnerWithoutAccessError):
        merge(source, target, "owner_id")

    target.refresh_from_db()
    assert target.owner == boss()


def test_undoing_brings_back_the_earlier_decision_about_the_pair() -> None:
    first, second = customer("Szkoła nr 1", nip=NIP), customer("Szkoła nr 2", nip=NIP)
    dismiss_duplicate(as_(boss()), pair_id=DuplicateCandidate.objects.get().pk)

    undo(merge(first, second))

    pair = DuplicateCandidate.objects.get()
    assert (pair.decision, pair.decided_by) == ("SEPARATE", boss())


@pytest.mark.parametrize("ends_with", ["undoing", "a change"])
def test_copy_of_the_old_card_goes_away_when_it_has_nothing_to_serve(
    pair: tuple[Customer, Customer], ends_with: str
) -> None:
    merged = merge(*pair, "name")
    assert merged.target_before["name"] == "Karczma Watra"

    if ends_with == "undoing":
        undo(merged)
    else:
        add_person(as_(boss()), customer_id=pair[1].pk, person=ANNA)

    merged.refresh_from_db()
    assert merged.target_before == {}


def test_history_says_who_could_see_the_card_after_merging(
    pair: tuple[Customer, Customer],
) -> None:
    merge(*pair)

    payload = Event.objects.get(type="customer.merged").payload
    assert payload["before"] == {"lines": ["BIZNES"]}
    assert payload["after"] == {"lines": ["BIZNES", "SKLEPY"]}


def test_card_of_somebody_who_left_can_take_another_one() -> None:
    gone = seller(BUSINESS, email="dawny@example.test")
    source, target = customer("Watra"), customer("Karczma Watra", owner=gone)
    gone.is_active = False
    gone.save()

    merge(source, target)

    assert customer_card(boss(), source.pk).id == target.pk


def test_undoing_cannot_give_a_card_to_somebody_who_has_never_seen_it() -> None:
    """The merged card has the lines of both, so a person of one line may open it."""
    source, target = customer("Hotel", BUSINESS), customer("Sklep", SHOPS)
    merged = merge(source, target)

    with pytest.raises(RecordDeniedError):
        undo_merge(as_(seller(BUSINESS)), merge_id=merged.pk)

    merged.refresh_from_db()
    assert merged.undone_at is None


def test_change_after_a_chain_of_merges_clears_every_copy() -> None:
    first, second, last = (customer(name) for name in ("Watra A", "Watra B", "Watra C"))
    merge(first, second, "name")
    merge(second, last, "name")
    assert CustomerMerge.objects.filter(target_before={}).count() == 0

    add_person(as_(boss()), customer_id=last.pk, person=ANNA)

    assert CustomerMerge.objects.filter(target_before={}).count() == 2


def test_card_offers_undoing_as_long_as_it_is_possible(pair: tuple[Customer, Customer]) -> None:
    source, target = pair
    merged = merge(source, target)

    offered = customer_card(boss(), target.pk).undoable_merge
    assert offered == UndoableMerge(merged.pk, CustomerName(source.pk, source.name))

    add_person(as_(boss()), customer_id=target.pk, person=ANNA)
    assert customer_card(boss(), target.pk).undoable_merge is None


def test_questions_about_one_card() -> None:
    first, second = customer("Szkoła nr 1", nip=NIP), customer("Szkoła nr 2", nip=NIP)
    customer("Hotel A", nip=OTHER_NIP)
    customer("Hotel B", nip=OTHER_NIP)

    (question,) = duplicates_to_decide(boss(), customer_id=second.pk).pairs

    assert (question.first.id, question.second.id) == (first.pk, second.pk)


def test_old_screen_of_a_person_does_not_pass_on_the_card_they_moved_to() -> None:
    """Both cards may have the same version, because each of them counts on its own."""
    source, target = customer("Watra", person=ANNA), customer("Karczma Watra")
    person = source.contacts.get()
    merge(source, target)
    now = Customer.objects.get(pk=target.pk).version

    with pytest.raises(CustomerChangedError):
        change_person(
            as_(boss()),
            contact_id=person.pk,
            customer_id=source.pk,
            version=now,
            person=PersonData(first_name="Ewa"),
        )
