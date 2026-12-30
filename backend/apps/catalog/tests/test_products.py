"""Products and their purchase prices (step 1.12, KA 1 and 2)."""

from datetime import date, timedelta
from typing import Any

import pytest

from apps.catalog.application.commands import add_product, add_purchase_price, change_product
from apps.catalog.application.dto import Parameter, ProductData
from apps.catalog.application.errors import (
    CatalogChangedError,
    CatalogNameMissingError,
    CatalogUnchangedError,
    InvalidAmountOfMoneyError,
    PriceEndsTooEarlyError,
    UnitMissingError,
)
from apps.catalog.application.queries import PAGE, product_card, product_list, purchase_price_on
from apps.catalog.models import Product, PurchasePrice
from apps.catalog.tests.builders import EAN, TODAY, as_, boss, price, priced, product
from core.auth.models import StaffUser
from core.auth.tests.builders import staff
from core.domain.ids import new_id
from core.domain.money import UnknownVatRateError
from core.events.models import Event
from core.permissions.application.access import AccessDeniedError
from core.permissions.application.records import RecordDeniedError
from core.permissions.models import AccessSwitch
from core.permissions.roles import Role
from core.permissions.switches import SwitchKind

pytestmark = pytest.mark.django_db
WEEK = timedelta(days=7)


def with_costs(user: StaffUser, *, enabled: bool) -> StaffUser:
    AccessSwitch.objects.create(user=user, kind=SwitchKind.PURCHASE_PRICES, enabled=enabled)
    return user


def names(text: str = "") -> list[str]:
    return [row.name for row in product_list(boss(), text=text).rows]


def test_product_keeps_everything_that_was_typed() -> None:
    data = ProductData(
        name="  Router   Alfa ",
        ean="590-1234123457",
        maker_symbol="AX-3000",
        brand="Zmyślona",
        category="sieci",
        parameters=(Parameter("Wi-Fi", "6"), Parameter("Porty", "4")),
        vat_rate="8",
        unit="kpl.",
    )

    shown = product_card(boss(), add_product(as_(boss()), product=data), day=TODAY)

    assert (shown.name, shown.ean, shown.ean_is_valid) == ("Router Alfa", EAN, True)
    assert (shown.vat_rate, shown.unit, shown.version) == ("8", "kpl.", 1)
    assert shown.parameters == data.parameters


@pytest.mark.parametrize(
    ("wrong", "error"),
    [
        ({"name": " "}, CatalogNameMissingError),
        ({"unit": " "}, UnitMissingError),
        ({"vat_rate": "22"}, UnknownVatRateError),
    ],
)
def test_wrong_product_is_refused(wrong: dict[str, Any], error: type[Exception]) -> None:
    with pytest.raises(error):
        product(**{"name": "Router", **wrong})
    assert not Product.objects.exists()


def test_two_products_may_have_one_ean_and_a_wrong_one_is_marked() -> None:
    product("Czarny", ean=EAN)
    product("Biały", ean=EAN)
    product("Z literówką", ean="5901234123458")

    rows = product_list(boss()).rows

    assert [(row.name, row.ean_is_valid) for row in rows] == [
        ("Biały", True),
        ("Czarny", True),
        ("Z literówką", False),
    ]
    assert names(EAN) == ["Biały", "Czarny"]
    assert names("5901234123458") == ["Z literówką"]


@pytest.mark.parametrize("text", ["router lodz", "ŁÓDŹ", "ax 3000", "ax-3000 router", "zmyslona"])
def test_product_is_found_by_any_words(text: str) -> None:
    product("Router Łódź", maker_symbol="AX-3000", brand="Zmyślona")
    product("Kamera")

    assert names(text) == ["Router Łódź"]


@pytest.mark.parametrize("text", ["---", "%", "router kamera"])
def test_text_that_fits_nothing_finds_nothing(text: str) -> None:
    product("Router")
    product("Kamera")

    assert names(text) == []


def test_change_says_which_fields_and_an_old_screen_is_refused() -> None:
    added = product(ean=EAN)
    changed = ProductData(name="Router Beta", ean="123")

    change_product(as_(boss()), product_id=added.pk, version=1, product=changed)

    assert Event.objects.get(type="catalog.product.changed").payload == {
        "data": {"fields": ["ean", "name"]}
    }
    assert names("beta") == ["Router Beta"]
    with pytest.raises(CatalogChangedError):
        change_product(as_(boss()), product_id=added.pk, version=1, product=changed)
    with pytest.raises(CatalogUnchangedError):
        change_product(as_(boss()), product_id=added.pk, version=2, product=changed)
    with pytest.raises(RecordDeniedError):
        change_product(as_(boss()), product_id=new_id(), version=1, product=changed)


def test_new_price_does_not_replace_the_old_one() -> None:
    added = priced("100.00", TODAY - WEEK)
    add_purchase_price(as_(boss()), product_id=added.pk, price=price("90.00", TODAY))

    def on(day: date) -> str | None:
        found = purchase_price_on(boss(), added.pk, day)
        return str(found.net.amount) if found else None

    assert [
        on(day)
        for day in (
            TODAY - WEEK - timedelta(days=1),
            TODAY - WEEK,
            TODAY - timedelta(days=1),
            TODAY,
            TODAY + WEEK,
        )
    ] == [None, "100.00", "100.00", "90.00", "90.00"]
    assert PurchasePrice.objects.count() == 2


def test_later_of_two_prices_from_one_day_counts() -> None:
    added = priced("100.00")
    add_purchase_price(as_(boss()), product_id=added.pk, price=price("95.00"))

    found = purchase_price_on(boss(), added.pk, TODAY)

    assert found
    assert str(found.net.amount) == "95.00"


def test_price_list_with_an_end_stops_counting_and_the_earlier_price_comes_back() -> None:
    added = priced("100.00", TODAY - WEEK)
    sale = price("80.00", TODAY, valid_to=TODAY + WEEK, supplier="Hurtownia Ćwiczebna")
    add_purchase_price(as_(boss()), product_id=added.pk, price=sale)

    last_day = purchase_price_on(boss(), added.pk, TODAY + WEEK)
    after = purchase_price_on(boss(), added.pk, TODAY + WEEK + timedelta(days=1))

    assert last_day
    assert after
    assert (str(last_day.net.amount), str(after.net.amount)) == ("80.00", "100.00")
    assert last_day.supplier == "Hurtownia Ćwiczebna"


def test_wrong_price_is_refused() -> None:
    added = product()

    for wrong, error in (
        (price("-0.01"), InvalidAmountOfMoneyError),
        (price(valid_to=TODAY - WEEK), PriceEndsTooEarlyError),
    ):
        with pytest.raises(error):
            add_purchase_price(as_(boss()), product_id=added.pk, price=wrong)
    assert not PurchasePrice.objects.exists()


def test_purchase_price_is_only_for_those_who_may_see_costs() -> None:
    added = priced("100.00")
    sales = staff("handlowiec@example.test", role=Role.SALES)
    shop = staff("sklep@example.test", role=Role.SHOP)
    trusted = with_costs(staff("a@example.test", role=Role.SHOP), enabled=True)
    limited = with_costs(staff("b@example.test", role=Role.SALES), enabled=False)

    for user in (sales, trusted):
        prices = product_card(user, added.pk, day=TODAY).prices
        assert prices
        assert purchase_price_on(user, added.pk, TODAY) == prices[0]
    for user in (shop, limited):
        assert product_card(user, added.pk, day=TODAY).prices is None
        with pytest.raises(AccessDeniedError):
            purchase_price_on(user, added.pk, TODAY)
    with pytest.raises(AccessDeniedError):
        add_purchase_price(as_(limited), product_id=added.pk, price=price())


def test_amounts_stay_out_of_the_log_and_of_texts() -> None:
    added = priced("123.45", supplier="Hurtownia Ćwiczebna")

    logged = str([*Event.objects.values_list("payload", flat=True)])
    card = repr(product_card(boss(), added.pk, day=TODAY))

    for hidden in ("123.45", "Hurtownia"):
        assert hidden not in logged
        assert hidden not in card


def test_list_comes_in_pages() -> None:
    for number in range(PAGE + 1):
        product(f"Produkt {number:02}")

    first = product_list(boss())
    second = product_list(boss(), after=first.rows[-1].id)

    assert (len(first.rows), first.has_more) == (PAGE, True)
    assert ([row.name for row in second.rows], second.has_more) == ([f"Produkt {PAGE}"], False)


def test_person_without_the_right_sees_no_catalog() -> None:
    added = product()
    nobody = staff(role=Role.TIME_ONLY)

    with pytest.raises(AccessDeniedError):
        product_list(nobody)
    with pytest.raises(AccessDeniedError):
        product_card(nobody, added.pk, day=TODAY)
    with pytest.raises(RecordDeniedError):
        product_card(boss(), new_id(), day=TODAY)


def test_card_says_which_price_counts_today() -> None:
    added = priced("100.00", TODAY - WEEK)
    ended = price("80.00", TODAY - WEEK, valid_to=TODAY - timedelta(days=1))
    for other in (ended, price("70.00", TODAY + WEEK)):
        add_purchase_price(as_(boss()), product_id=added.pk, price=other)

    card = product_card(boss(), added.pk, day=TODAY)

    assert card.prices
    amounts = {one.id: str(one.net.amount) for one in card.prices}
    assert card.current_price_id
    assert (len(amounts), amounts[card.current_price_id]) == (3, "100.00")


def test_list_of_products_takes_one_query(django_assert_num_queries: Any) -> None:
    user = boss()
    for number in range(3):
        product(f"Produkt {number}")

    with django_assert_num_queries(1):
        product_list(user, text="produkt")
