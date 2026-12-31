"""An offer of another line does not exist for this person (docs/21 §2, step 1.14)."""

import inspect
from collections.abc import Callable
from uuid import UUID

import pytest

from apps.offers.application import commands, queries
from apps.offers.application.dto import OfferFilters
from apps.offers.domain.states import OfferKind
from apps.offers.models import Offer
from apps.offers.tests.builders import offer
from core.actions.registry import registry
from core.auth.models import StaffUser
from core.auth.tests.builders import staff
from core.domain.ids import new_id
from core.domain.lines import BusinessLine
from core.permissions.application.access import AccessDeniedError
from core.permissions.application.records import RecordDeniedError
from core.permissions.roles import Role
from tests.company import as_, customer, seller
from tests.work import new_case

pytestmark = pytest.mark.django_db
SHOPS = BusinessLine.SHOPS

QUERIES: dict[str, Callable[[StaffUser, UUID], object]] = {
    "offer_list": lambda user, _pk: queries.offer_list(user, OfferFilters()),
    "offer_row": queries.offer_row,
}


def outsider() -> StaffUser:
    return seller(SHOPS, email="sklep@example.test")


def test_offer_of_another_line_cannot_be_read() -> None:
    foreign, person = offer(), outsider()

    for pk in (foreign.pk, new_id()):
        with pytest.raises(RecordDeniedError):
            queries.offer_row(person, pk)
    assert queries.offer_list(person, OfferFilters()).rows == ()
    assert queries.offer_list(person, OfferFilters(case_id=foreign.case_id)).rows == ()


@pytest.mark.parametrize("name", QUERIES)
def test_every_query_asks_for_the_right_itself(name: str) -> None:
    known = offer()

    with pytest.raises(AccessDeniedError):
        QUERIES[name](staff("lada@example.test", role=Role.SHOP), known.pk)


def test_every_query_is_in_the_table() -> None:
    names = {
        name
        for name, one in vars(queries).items()
        if inspect.isfunction(one) and one.__module__ == queries.__name__ and name[0] != "_"
    }

    assert names == QUERIES.keys()


def test_nobody_makes_an_offer_in_a_case_of_another_line() -> None:
    foreign, person = new_case(), outsider()

    for case_id in (foreign.pk, new_id()):
        with pytest.raises(RecordDeniedError):
            commands.create_offer(as_(person), case_id=case_id, kind=OfferKind.FULL)

    assert not Offer.objects.exists()


def test_customer_of_another_line_has_no_name_on_the_offer() -> None:
    anna = seller()
    known = offer(anna)
    Offer.objects.filter(pk=known.pk).update(customer_id=customer("Sklep", SHOPS).pk)

    assert queries.offer_row(anna, known.pk).customer is None


def test_no_action_on_an_offer_is_open_to_an_agent() -> None:
    """Every one of them sets a price or speaks to the customer (docs/05 §4)."""
    of_offers = [one.info for one in registry if one.info.name.startswith("offers.")]

    assert of_offers
    assert {info.name for info in of_offers if not info.human_only} == set()
