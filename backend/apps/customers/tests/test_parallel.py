"""Two people work on the same customer at the same moment (step 1.1, KA 2 and 3)."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import UUID

import pytest
from django.db import connection, transaction

from apps.customers.application.commands import create_customer, merge_customers
from apps.customers.application.errors import CustomerClosedError
from apps.customers.application.writing import locked_card
from apps.customers.models import Customer, CustomerMerge, DuplicateCandidate
from apps.customers.tests.builders import ANNA, NIP, as_, boss, card, customer

ROUNDS = 5


def at_the_same_moment(*actions: Callable[[], object]) -> list[object]:
    """What each of them returned or raised."""
    start = Barrier(len(actions), timeout=5)

    def run(action: Callable[[], object]) -> object:
        try:
            connection.ensure_connection()
            start.wait()
            return action()
        except Exception as error:  # noqa: BLE001 why: the test looks at every error
            return error
        finally:
            connection.close()

    with ThreadPoolExecutor(len(actions)) as pool:
        return list(pool.map(run, actions))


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
