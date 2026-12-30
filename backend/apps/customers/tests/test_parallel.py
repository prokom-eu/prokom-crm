"""Two people work on the same customer at the same moment (step 1.1, KA 2 and 3)."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from time import monotonic, sleep
from uuid import UUID

import pytest
from django.db import connection, transaction

from apps.customers.application.commands import (
    change_address,
    create_customer,
    merge_customers,
    remove_address,
    undo_merge,
)
from apps.customers.application.dto import AddressData
from apps.customers.application.errors import CustomerChangedError, CustomerClosedError
from apps.customers.application.writing import locked_card
from apps.customers.domain.cards import AddressKind
from apps.customers.models import Address, Customer, CustomerMerge, DuplicateCandidate
from apps.customers.tests.builders import (
    ANNA,
    NIP,
    SHOPS,
    address_of,
    as_,
    boss,
    card,
    customer,
    seller,
)
from tests.parallel import at_the_same_moment

ROUNDS = 5


@pytest.mark.django_db(transaction=True)
def test_two_people_adding_the_same_customer_at_once_get_the_question() -> None:
    who = boss()
    for number in range(ROUNDS):

        def add(name: str) -> object:
            new = card(name, nip=NIP)
            return create_customer(as_(who), card=new, owner_id=who.pk, person=ANNA)

        at_the_same_moment(lambda: add("Watra A"), lambda: add("Watra B"))

        cards = (number + 1) * 2
        assert Customer.objects.count() == cards
        assert DuplicateCandidate.objects.count() == cards * (cards - 1) / 2


@pytest.mark.django_db(transaction=True)
def test_two_people_merging_the_same_cards_the_other_way_round_do_it_once() -> None:
    who = boss()

    def merging(source: Customer, target: Customer) -> Callable[[], object]:
        return lambda: merge_customers(as_(who), source_id=source.pk, target_id=target.pk)

    for _round in range(ROUNDS):
        one, other = customer("Watra"), customer("Karczma")

        ends = at_the_same_moment(merging(one, other), merging(other, one))

        assert [type(end) for end in ends].count(CustomerClosedError) == 1

    assert CustomerMerge.objects.count() == ROUNDS


@pytest.mark.django_db(transaction=True)
def test_card_open_for_a_change_does_not_stop_others_from_adding_a_similar_one() -> None:
    """Otherwise the two would wait for each other, and one of them would get an error."""
    who, first = boss(), customer("Watra A", nip=NIP)

    def add() -> UUID:
        try:
            with connection.cursor() as cursor:
                cursor.execute("SET lock_timeout = '3s'")
            return create_customer(as_(who), card=card("Watra B", nip=NIP), owner_id=who.pk)
        finally:
            connection.close()

    with ThreadPoolExecutor(1) as pool, transaction.atomic():
        locked_card(as_(who), first.pk)
        second = pool.submit(add).result(timeout=10)

    assert DuplicateCandidate.objects.get().second_id == second


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("act", [change_address, remove_address])
def test_address_that_goes_back_to_another_card_is_out_of_reach(act: Callable[..., None]) -> None:
    """The person sees one of the two cards, and guesses the version from after the undoing."""
    who, shop = boss(), seller(SHOPS)
    hotel, kiosk = customer("Hotel"), customer("Kiosk", SHOPS)
    place = address_of(hotel)
    merge = merge_customers(as_(who), source_id=hotel.pk, target_id=kiosk.pk)
    kiosk.refresh_from_db()
    wanted = AddressData(kind=AddressKind.DELIVERY, city="Zakopane")
    more = {"address": wanted} if act is change_address else {}

    end = _while_it_lasts(
        lambda: undo_merge(as_(who), merge_id=merge),
        lambda: act(
            as_(shop),
            address_id=place.pk,
            customer_id=kiosk.pk,
            version=kiosk.version + 1,
            **more,
        ),
    )

    assert isinstance(end, CustomerChangedError)
    kept = Address.objects.get()
    assert (kept.customer, kept.city) == (hotel, "Rabka-Zdrój")


def _while_it_lasts(first: Callable[[], object], second: Callable[[], object]) -> object:
    """The second one starts before the first one ends, and has to wait for it."""

    def run() -> object:
        try:
            return second()
        except Exception as error:  # noqa: BLE001 why: the test looks at every error
            return error
        finally:
            connection.close()

    with ThreadPoolExecutor(1) as pool:
        with transaction.atomic():
            first()
            waiting = pool.submit(run)
            _wait_for_a_lock()
        return waiting.result(timeout=5)


def _wait_for_a_lock() -> None:
    end = monotonic() + 3
    while monotonic() < end:
        with connection.cursor() as cursor:
            # why: pg_stat_activity would show the same picture for the whole transaction.
            cursor.execute(
                "SELECT count(*) FROM pg_locks"
                " WHERE NOT granted AND pg_backend_pid() = ANY(pg_blocking_pids(pid))"
            )
            if cursor.fetchone()[0]:
                return
        sleep(0.01)
    raise AssertionError("nobody waits")  # noqa: TRY003 why: only for the reader of a failed test
