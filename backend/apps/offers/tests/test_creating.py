"""A new offer: its number, its first version and what the system fills in (step 1.14)."""

from dataclasses import replace
from datetime import date, datetime
from typing import Any
from uuid import UUID

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.offers.application.commands import create_offer
from apps.offers.application.dto import OfferFilters
from apps.offers.application.errors import OfferCaseClosedError
from apps.offers.application.queries import offer_list, offer_row
from apps.offers.domain.pricing import Basis
from apps.offers.domain.states import OfferKind, OfferState
from apps.offers.models import Offer
from apps.offers.tests.builders import offer, offer_in
from core.calendar.clock import FixedClock
from core.domain.lines import BusinessLine
from core.events.models import Event
from core.settings.application.commands import change_setting
from core.settings.registry import InvalidSettingError
from tests.company import as_, boss, customer, seller
from tests.work import closed, led_by, new_case

pytestmark = pytest.mark.django_db
SHOPS = BusinessLine.SHOPS


def test_new_offer_starts_as_a_draft_of_its_case() -> None:
    anna, hotel = seller(), customer()
    case = led_by(anna, customer_id=hotel.pk)

    added = create_offer(as_(anna), case_id=case.pk, kind=OfferKind.FULL)

    row = offer_row(anna, added)
    assert (row.number, row.state, row.version) == ("BIZ/2027/01/001", OfferState.DRAFT, 1)
    assert (row.line, row.version_number) == (BusinessLine.BUSINESS, 1)
    assert row.case is not None
    assert row.customer is not None
    assert (row.case.id, row.customer.id) == (case.pk, hotel.pk)
    assert (row.issuer_id, row.issuer_name) == (anna.pk, anna.full_name)
    event = Event.objects.get(type="offer.created")
    assert (event.actor_id, event.case_id, event.customer_id) == (anna.pk, case.pk, hotel.pk)
    assert event.payload == {
        "after": {"kind": "FULL", "line": "BIZNES", "number": "BIZ/2027/01/001"}
    }


def test_every_line_and_month_counts_from_one() -> None:
    january, february = (
        as_(boss()),
        replace(as_(boss()), clock=FixedClock(datetime.fromisoformat("2027-02-01T09:00:00+01:00"))),
    )
    business, shops = new_case(), new_case(SHOPS)

    for ctx, case in (
        (january, business),
        (replace(january, idempotency_key="k2"), business),
        (replace(january, idempotency_key="k3"), shops),
        (february, business),
    ):
        create_offer(ctx, case_id=case.pk, kind=OfferKind.FULL)

    numbers = Offer.objects.order_by("id").values_list("number", flat=True)
    assert [*numbers] == [
        "BIZ/2027/01/001",
        "BIZ/2027/01/002",
        "SKL/2027/01/001",
        "BIZ/2027/02/001",
    ]


def test_month_is_the_one_on_the_clock_of_the_company() -> None:
    night = FixedClock(datetime.fromisoformat("2027-01-31T23:30:00+00:00"))

    added = create_offer(
        replace(as_(boss()), clock=night), case_id=new_case().pk, kind=OfferKind.FULL
    )

    assert Offer.objects.get(pk=added).number == "BIZ/2027/02/001"


def test_company_sets_the_pattern_and_the_validity() -> None:
    change_setting(as_(boss()), key="offers.number_pattern", value="{number}-{line}-{month}-{year}")
    change_setting(as_(boss()), key="offers.valid_days_full", value=30)

    row = offer_row(boss(), offer().pk)

    assert (row.number, row.valid_until) == ("001-BIZ-01-2027", date(2027, 2, 13))


@pytest.mark.parametrize("pattern", ["{line}/{number}", 14, None])
def test_pattern_that_could_repeat_a_number_is_not_saved(pattern: object) -> None:
    with pytest.raises(InvalidSettingError):
        change_setting(as_(boss()), key="offers.number_pattern", value=pattern)


@pytest.mark.parametrize(
    ("customer_kind", "kind", "basis", "valid_until"),
    [
        ("COMPANY", OfferKind.FULL, Basis.NET, date(2027, 1, 28)),
        ("INSTITUTION", OfferKind.FULL, Basis.NET, date(2027, 1, 28)),
        ("PERSON", OfferKind.FULL, Basis.GROSS, date(2027, 1, 28)),
        ("COMPANY", OfferKind.QUICK, Basis.GROSS, date(2027, 1, 21)),
    ],
)
def test_customer_and_kind_say_how_it_is_counted_and_how_long_it_is_valid(
    customer_kind: str, kind: OfferKind, basis: Basis, valid_until: date
) -> None:
    case = led_by(boss(), customer_id=customer(kind=customer_kind).pk)

    row = offer_row(boss(), offer_in(case.pk, kind).pk)

    assert (row.basis, row.valid_until) == (basis, valid_until)


def test_case_without_a_customer_may_have_an_offer() -> None:
    row = offer_row(boss(), offer().pk)

    assert (row.customer, row.basis) == (None, Basis.NET)


def test_closed_case_gets_no_offer() -> None:
    case = closed(boss())

    with pytest.raises(OfferCaseClosedError):
        create_offer(as_(boss()), case_id=case.pk, kind=OfferKind.FULL)

    assert not Offer.objects.exists()


def test_case_waits_until_its_offer_is_there() -> None:
    """So nobody closes it between the check and the saving."""
    case = new_case()

    with CaptureQueriesContext(connection) as asked:
        offer_in(case.pk)

    locks = [one["sql"] for one in asked if "FOR NO KEY UPDATE" in one["sql"]]
    assert any("cases_case" in sql for sql in locks)


def _pages(**filters: object) -> list[UUID]:
    found = offer_list(boss(), OfferFilters(**filters))  # type: ignore[arg-type]  # why: given by a test
    return [row.id for row in found.rows]


def test_list_shows_the_newest_first_and_can_be_narrowed() -> None:
    first, shop = offer(), offer(line=SHOPS)
    quick = offer(kind=OfferKind.QUICK)

    assert _pages() == [quick.pk, shop.pk, first.pk]
    assert _pages(line=SHOPS) == [shop.pk]
    assert _pages(kind=OfferKind.QUICK) == [quick.pk]
    assert _pages(case_id=first.case_id) == [first.pk]
    assert _pages(text="biz/2027/01/002") == [quick.pk]
    assert _pages(state=OfferState.SENT) == []
    after = offer_list(boss(), OfferFilters(), after=quick.pk)
    assert [row.id for row in after.rows] == [shop.pk, first.pk]


def test_list_asks_the_database_the_same_number_of_times_for_more_offers(
    django_assert_max_num_queries: Any,
) -> None:
    for _ in range(4):
        offer_in(led_by(boss(), customer_id=customer().pk).pk)

    # One reads who leads, two whether the cases are turned on; none is asked for each offer.
    with django_assert_max_num_queries(11):
        assert len(offer_list(boss(), OfferFilters()).rows) == 4


def test_list_leaves_the_long_texts_in_the_database() -> None:
    offer()

    with CaptureQueriesContext(connection) as asked:
        offer_list(boss(), OfferFilters())

    versions = [one["sql"] for one in asked if 'FROM "offers_offerversion"' in one["sql"]]
    assert versions
    assert not any('"terms"' in sql or '"intro"' in sql for sql in versions)
