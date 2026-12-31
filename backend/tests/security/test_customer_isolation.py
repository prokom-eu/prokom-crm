"""A customer of another line does not exist for this person (docs/21 §2 step 1.1, KA 5)."""

import inspect
from collections.abc import Callable
from uuid import UUID

import pytest

from apps.customers.application import commands, queries, work
from apps.customers.application.dto import AddressData, CustomerFilters, PersonData
from apps.customers.domain.cards import AddressKind
from apps.customers.models import (
    Address,
    Consent,
    Contact,
    Customer,
    CustomerMerge,
    DuplicateCandidate,
)
from apps.customers.tests.builders import (
    ANNA,
    BUSINESS,
    NIP,
    SHOPS,
    YES,
    address_of,
    as_,
    boss,
    card,
    customer,
    on_screen,
    seller,
)
from core.actions.application.context import Context
from core.actions.registry import registry
from core.auth.models import StaffUser
from core.events.models import Event
from core.permissions.application.access import AccessDeniedError
from core.permissions.application.records import RecordDeniedError
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db
EWA = PersonData(first_name="Ewa")
DELIVERY = AddressData(kind=AddressKind.DELIVERY, city="Rabka-Zdrój")

ON_A_CARD: dict[str, Callable[[Context, UUID], object]] = {
    "customers.edit": lambda ctx, pk: commands.edit_customer(
        ctx, customer_id=pk, version=Customer.objects.get(pk=pk).version, card=card("Inny")
    ),
    "customers.assign": lambda ctx, pk: commands.assign_owner(
        ctx, customer_id=pk, owner_id=seller(email="nowa@example.test").pk
    ),
    "customers.archive": lambda ctx, pk: commands.archive_customer(ctx, customer_id=pk),
    "customers.note_call": lambda ctx, pk: commands.note_call(ctx, customer_id=pk),
    "customers.add_person": lambda ctx, pk: commands.add_person(ctx, customer_id=pk, person=EWA),
    "customers.change_person": lambda ctx, pk: commands.change_person(
        ctx, **on_screen(Contact.objects.get(customer=pk)), person=EWA
    ),
    "customers.add_address": lambda ctx, pk: commands.add_address(
        ctx, customer_id=pk, address=DELIVERY
    ),
    "customers.change_address": lambda ctx, pk: commands.change_address(
        ctx, address_id=address_on(pk).pk, customer_id=pk, version=1, address=DELIVERY
    ),
    "customers.remove_address": lambda ctx, pk: commands.remove_address(
        ctx, address_id=address_on(pk).pk, customer_id=pk, version=1
    ),
    "customers.give_consent": lambda ctx, pk: commands.give_consent(
        ctx, contact_id=Contact.objects.get(customer=pk).pk, consent=YES
    ),
    "customers.withdraw_consent": lambda ctx, pk: commands.withdraw_consent(
        ctx, consent_id=Consent.objects.get(contact__customer=pk).pk
    ),
    "customers.merge": lambda ctx, pk: commands.merge_customers(
        ctx, source_id=pk, target_id=customer("Hotel").pk
    ),
    "customers.dismiss_duplicate": lambda ctx, pk: commands.dismiss_duplicate(
        ctx, pair_id=DuplicateCandidate.objects.get(first=pk).pk
    ),
}
# Adding a card has no card to look at, and undoing a merge has a test of its own below.
WITHOUT_A_CARD = {"customers.create", "customers.undo_merge"}
QUERIES: dict[str, Callable[[StaffUser, UUID], object]] = {
    "customer_card": queries.customer_card,
    "customer_timeline": queries.customer_timeline,
    "customer_list": lambda user, _pk: queries.customer_list(user, CustomerFilters()),
    "duplicates_to_decide": lambda user, _pk: queries.duplicates_to_decide(user),
    "possible_owners": lambda user, _pk: queries.possible_owners(user),
}


def address_on(pk: UUID) -> Address:
    return address_of(Customer.objects.get(pk=pk))


def foreign_card() -> UUID:
    added = customer("Sklep", SHOPS, nip=NIP, person=ANNA)
    commands.give_consent(as_(boss()), contact_id=added.contacts.get().pk, consent=YES)
    customer("Sklep Maria W.", SHOPS, nip=NIP)
    return added.pk


def test_every_action_on_a_card_is_in_the_table() -> None:
    names = {action.info.name for action in registry if action.info.name.startswith("customers.")}

    assert names == ON_A_CARD.keys() | WITHOUT_A_CARD


def test_every_query_is_in_the_table() -> None:
    """Steps of other functions, which give numbers and no data, are named here on purpose."""
    names = {
        name
        for name, one in vars(queries).items()
        if inspect.isfunction(one) and one.__module__ == queries.__name__ and name[0] != "_"
    }

    # Names for other apps have a test of their own below.
    assert names == QUERIES.keys() | {"current_id", "family_of", "names_of"}


def test_other_apps_learn_nothing_about_a_customer_of_another_line() -> None:
    pk = foreign_card()
    anna = seller(BUSINESS)

    assert work.named_customers(anna, {pk}) == {}
    assert not work.sees_customer(anna, pk)
    for refused in (work.customer_for_work, work.cards_of_customer):
        with pytest.raises(RecordDeniedError):
            refused(anna, pk)


@pytest.mark.parametrize("action", ON_A_CARD)
def test_nobody_changes_a_customer_of_another_line(action: str) -> None:
    pk = foreign_card()
    anna = seller(BUSINESS)
    before = Event.objects.filter(customer_id=pk).count()

    with pytest.raises(RecordDeniedError):
        ON_A_CARD[action](as_(anna), pk)

    assert Event.objects.filter(customer_id=pk).count() == before


@pytest.mark.parametrize("query", ["customer_card", "customer_timeline"])
def test_nobody_reads_a_customer_of_another_line(query: str) -> None:
    pk = foreign_card()

    with pytest.raises(RecordDeniedError):
        QUERIES[query](seller(BUSINESS), pk)


def test_customer_of_another_line_is_on_no_list() -> None:
    foreign_card()
    anna = seller(BUSINESS)

    for text in ("", "Sklep", NIP, "600 000", "anna@przy"):
        assert queries.customer_list(anna, CustomerFilters(text=text)).rows == ()
    assert queries.duplicates_to_decide(anna).pairs == ()
    foreign = Customer.objects.first()
    assert foreign
    assert queries.duplicates_to_decide(anna, customer_id=foreign.pk).pairs == ()


@pytest.mark.parametrize("role", [Role.SHOP, Role.TIME_ONLY])
@pytest.mark.parametrize("query", QUERIES)
def test_line_alone_does_not_give_the_right_to_customers(query: str, role: Role) -> None:
    pk = foreign_card()

    with pytest.raises(AccessDeniedError):
        QUERIES[query](seller(SHOPS, role=role), pk)


def test_merge_is_undone_only_by_somebody_who_sees_both_cards() -> None:
    source, target = customer("Hotel", BUSINESS), customer("Sklep", SHOPS)
    merge_id = commands.merge_customers(as_(boss()), source_id=source.pk, target_id=target.pk)

    with pytest.raises(RecordDeniedError):
        commands.undo_merge(as_(seller(SHOPS)), merge_id=merge_id)

    assert CustomerMerge.objects.get().undone_at is None
    assert (
        queries.customer_card(seller(SHOPS, email="a@example.test"), target.pk).undoable_merge
        is None
    )
    assert queries.customer_card(seller(email="b@example.test"), target.pk).undoable_merge is None


def test_history_does_not_name_a_card_of_another_line() -> None:
    kuba = seller(SHOPS)
    source, target = customer("Hotel", BUSINESS), customer("Sklep", SHOPS)
    merge_id = commands.merge_customers(as_(boss()), source_id=source.pk, target_id=target.pk)
    commands.undo_merge(as_(boss()), merge_id=merge_id)

    assert str(source.pk) in str(queries.customer_timeline(boss(), target.pk))
    assert str(source.pk) not in str(queries.customer_timeline(kuba, target.pk))


def test_history_does_not_say_that_a_similar_card_exists() -> None:
    first = customer("Szkoła nr 1", nip=NIP)
    customer("Szkoła nr 2", nip=NIP)
    commands.dismiss_duplicate(as_(boss()), pair_id=DuplicateCandidate.objects.get().pk)

    shown = {event.type for event in queries.customer_timeline(boss(), first.pk).events}

    assert shown == {"customer.created"}
