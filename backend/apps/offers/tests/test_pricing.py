"""Money of an offer (docs/07 §3). Shared cases: `shared/test-vectors/money-*.jsonl`."""

import ast
import json
import sys
from dataclasses import replace
from datetime import date
from decimal import ROUND_DOWN, Decimal, localcontext
from fractions import Fraction
from pathlib import Path
from random import Random
from typing import Any, cast

import pytest

from apps.offers.domain import pricing
from apps.offers.domain.pricing import (
    Basis,
    InvalidDiscountError,
    InvalidPercentError,
    InvalidPriceError,
    InvalidQuantityError,
    Line,
    LineWarning,
    PriceMethod,
    Purchase,
    price_from_purchase,
    profit_of,
    totals_of,
    warnings_of,
)
from core.domain.money import VAT_RATES, CurrencyMismatchError, Money, vat_rate_on

VECTORS = Path(__file__).resolve().parents[4] / "shared/test-vectors"
TODAY = date(2027, 1, 14)
RATES = {rate.code: rate for rate in VAT_RATES}


def cases(file: str) -> list[Any]:
    rows = (VECTORS / file).read_text("utf8").splitlines()
    return [pytest.param(row, id=row.get("name")) for row in map(json.loads, filter(None, rows))]


def pln(amount: str) -> Money:
    return Money(Decimal(amount))


def line(price: str = "100.00", **changes: Any) -> Line:
    purchase = changes.pop("purchase", None)
    return Line(
        **{
            "unit_price": pln(price),
            "entered_as": Basis.NET,
            "vat_rate": RATES["23"],
            "quantity": Decimal(1),
            "purchase": Purchase(pln(purchase), TODAY) if purchase else None,
            **changes,
        }
    )


def as_text(money: Money) -> str:
    return str(money.amount)


@pytest.mark.parametrize("case", cases("money-totals.jsonl"))
def test_totals(case: dict[str, Any]) -> None:
    basis = Basis(case["basis"])
    lines = [
        Line(
            unit_price=pln(one["unit_price"]),
            entered_as=Basis(one["entered_as"]),
            vat_rate=vat_rate_on(one["vat_rate"], TODAY),
            quantity=Decimal(one["quantity"]),
            discount_percent=Decimal(one["discount_percent"]),
        )
        for one in case["lines"]
    ]

    totals = totals_of(lines, basis)

    assert {
        "lines": [{f"line_{basis.lower()}": as_text(line.value)} for line in totals.lines],
        "by_rate": [
            {
                "vat_rate": rate.vat_rate.code,
                "net": as_text(rate.net),
                "vat": as_text(rate.vat),
                "gross": as_text(rate.gross),
            }
            for rate in totals.by_rate
        ],
        "net": as_text(totals.net),
        "vat": as_text(totals.vat),
        "gross": as_text(totals.gross),
    } == case["expected"]


@pytest.mark.parametrize("case", cases("money-profit.jsonl"))
def test_profit(case: dict[str, Any]) -> None:
    sold = line(
        case["sale_unit_net"],
        quantity=Decimal(case["quantity"]),
        purchase=case["purchase_unit_net"],
    )

    profit = profit_of([sold], Basis.NET)

    margin, markup = profit.margin_percent, profit.markup_percent
    assert profit.profit is not None
    assert {
        "sale_net": as_text(profit.sale_net),
        "cost_net": as_text(profit.cost_net),
        "profit": as_text(profit.profit),
        "margin_percent": None if margin is None else str(margin),
        "markup_percent": None if markup is None else str(markup),
    } == case["expected"]


@pytest.mark.parametrize("case", cases("money-price-from-cost.jsonl"))
def test_price_from_purchase(case: dict[str, str]) -> None:
    price = price_from_purchase(
        pln(case["purchase_unit_net"]), PriceMethod(case["method"]), Decimal(case["percent"])
    )

    assert as_text(price) == case["expected_sale_unit_net"]


def random_lines(dice: Random) -> list[Line]:
    return [
        line(
            str(Decimal(dice.randrange(1_000_000)) / 100),
            entered_as=dice.choice(list(Basis)),
            vat_rate=dice.choice(VAT_RATES),
            quantity=Decimal(dice.randrange(1, 20_000)) / 1000,
            discount_percent=Decimal(dice.randrange(10_001)) / 100,
            purchase=dice.choice([None, "10.00", "250.55"]),
        )
        for _ in range(dice.randrange(1, 9))
    ]


@pytest.mark.parametrize("basis", Basis)
def test_totals_always_add_up_and_order_changes_nothing(basis: Basis) -> None:
    dice = Random(1)  # noqa: S311 why: made-up offers, the same in every run
    for _ in range(300):
        lines = random_lines(dice)
        totals = totals_of(lines, basis)
        assert all(rate.net + rate.vat == rate.gross for rate in totals.by_rate)
        assert totals.net + totals.vat == totals.gross

        shuffled = dice.sample(lines, len(lines))

        other = totals_of(shuffled, basis)
        assert (other.by_rate, other.net, other.vat, other.gross) == (
            totals.by_rate,
            totals.net,
            totals.vat,
            totals.gross,
        )
        assert profit_of(shuffled, basis) == profit_of(lines, basis)


@pytest.mark.parametrize("rate", VAT_RATES, ids=lambda rate: rate.code)
def test_tax_inside_a_gross_sum_is_the_one_from_the_law(rate: Any) -> None:
    """gross * rate / (100 + rate), rounded once (art. 106e of the VAT act)."""
    for groszy in range(20_000):
        gross = Money(Decimal(groszy) / 100)
        exact = Fraction(groszy) * int(rate.percent) / (100 + int(rate.percent))
        expected = Decimal(int(exact + Fraction(1, 2))) / 100

        sold = line(as_text(gross), entered_as=Basis.GROSS, vat_rate=rate)

        assert totals_of([sold], Basis.GROSS).vat.amount == expected


def test_discount_is_taken_from_the_price_that_the_person_typed() -> None:
    """Counted the other way round, both prices would be higher by a grosz."""
    gross = line("11.99", entered_as=Basis.GROSS, discount_percent=Decimal(15))
    net = line("10.99", discount_percent=Decimal(10))

    assert as_text(totals_of([gross], Basis.NET).net) == "8.28"
    assert as_text(totals_of([net], Basis.GROSS).gross) == "12.16"


def test_exempt_and_zero_rate_are_two_rows() -> None:
    sold = [line(vat_rate=RATES[code]) for code in ("zw", "0", "np", "23", "8", "zw")]

    by_rate = totals_of(sold, Basis.NET).by_rate

    assert [(one.vat_rate.code, as_text(one.net)) for one in by_rate] == [
        ("23", "100.00"),
        ("8", "100.00"),
        ("0", "100.00"),
        ("np", "100.00"),
        ("zw", "200.00"),
    ]


def test_offer_without_lines_is_worth_nothing() -> None:
    totals, profit = totals_of([], Basis.NET), profit_of([], Basis.NET)

    assert (totals.by_rate, totals.gross) == ((), pln("0.00"))
    assert (profit.profit, profit.margin_percent, profit.markup_percent) == (pln("0"), None, None)


def test_profit_says_how_many_lines_it_does_not_know() -> None:
    lines = [line("110.00", purchase="100.00"), line("999.00"), line("5.00")]

    profit = profit_of(lines, Basis.NET)

    assert (profit.profit, profit.sale_net, profit.unknown_lines) == (pln("10"), pln("110"), 2)
    assert profit.margin_percent == Decimal("9.09")


def test_profit_is_net_also_when_the_customer_sees_gross_prices() -> None:
    sold = line("1849.00", entered_as=Basis.GROSS, purchase="1400.00")

    assert profit_of([sold], Basis.GROSS).profit == pln("103.25")


@pytest.mark.parametrize(
    ("price", "warned"), [("99.99", True), ("100.00", False), ("100.01", False)]
)
@pytest.mark.parametrize("basis", Basis)
def test_price_below_purchase(price: str, warned: bool, basis: Basis) -> None:
    sold = line(price, purchase="100.00")

    warnings = warnings_of(sold, basis, fresh_since=TODAY)

    assert warnings == ({LineWarning.BELOW_PURCHASE} if warned else set())


def test_discount_may_push_the_price_below_purchase() -> None:
    sold = line("110.00", purchase="100.00", discount_percent=Decimal(10))

    assert warnings_of(sold, Basis.NET, fresh_since=TODAY) == {LineWarning.BELOW_PURCHASE}


def test_missing_and_old_purchase_price() -> None:
    known = line(purchase="50.00")
    day_after = date(2027, 1, 15)

    assert warnings_of(line(), Basis.NET, fresh_since=TODAY) == {LineWarning.NO_PURCHASE_PRICE}
    assert warnings_of(known, Basis.NET, fresh_since=TODAY) == set()
    assert warnings_of(known, Basis.NET, fresh_since=day_after) == {LineWarning.OLD_PURCHASE_PRICE}


@pytest.mark.parametrize(
    "quantity", ["0", "-1", "1.0001", "1000000", "1E+999999", "NaN", "Infinity"]
)
def test_wrong_quantity(quantity: str) -> None:
    with pytest.raises(InvalidQuantityError):
        line(quantity=Decimal(quantity))


@pytest.mark.parametrize("percent", ["-0.01", "100.01", "NaN", "1.001"])
def test_wrong_discount(percent: str) -> None:
    with pytest.raises(InvalidDiscountError):
        line(discount_percent=Decimal(percent))


def test_negative_price_is_refused() -> None:
    with pytest.raises(InvalidPriceError):
        line("-0.01")
    with pytest.raises(InvalidPriceError):
        line(purchase="-0.01")


@pytest.mark.parametrize(
    ("method", "percent"),
    [
        ("MARKUP", "-1"),
        ("MARGIN", "-1"),
        ("MARGIN", "100"),
        ("MARKUP", "NaN"),
        ("MARKUP", "1E+999999"),
    ],
)
def test_wrong_markup_or_margin(method: str, percent: str) -> None:
    with pytest.raises(InvalidPercentError):
        price_from_purchase(pln("100"), PriceMethod(method), Decimal(percent))


def test_float_is_refused() -> None:
    with pytest.raises(TypeError):
        line(quantity=1.5)


def test_two_currencies_do_not_add_up() -> None:
    euro = line(unit_price=Money(Decimal(1), "EUR"))

    assert totals_of([euro], Basis.NET).gross == Money(Decimal("1.23"), "EUR")
    with pytest.raises(CurrencyMismatchError):
        totals_of([euro, line()], Basis.NET)
    with pytest.raises(CurrencyMismatchError):
        line(purchase="1.00", unit_price=Money(Decimal(1), "EUR"))


def test_pricing_needs_only_the_standard_library_and_the_core_domain() -> None:
    tree = ast.parse(Path(pricing.__file__).read_text("utf8"))
    froms = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    plain = {n.name for node in ast.walk(tree) if isinstance(node, ast.Import) for n in node.names}

    outside = {
        name
        for name in froms | plain
        if name is None
        or not (name.startswith("core.domain.") or name.split(".")[0] in sys.stdlib_module_names)
    }

    assert outside == set()


def test_result_does_not_depend_on_the_settings_of_decimal() -> None:
    sold = [line("1849.99", entered_as=Basis.GROSS, purchase="1400.00")]
    expected = (totals_of(sold, Basis.GROSS), profit_of(sold, Basis.GROSS))

    with localcontext(prec=4, rounding=ROUND_DOWN):
        assert (totals_of(sold, Basis.GROSS), profit_of(sold, Basis.GROSS)) == expected


def test_text_from_a_form_counts_like_the_value_and_a_typo_is_an_error() -> None:
    """A wrong branch here would take a markup for a margin without a word."""
    text: Any = "NET"
    sold = line(entered_as=text, purchase="50.00")

    assert price_from_purchase(pln("100"), cast("Any", "MARKUP"), Decimal(10)) == pln("110")
    assert totals_of([sold], text) == totals_of([line()], Basis.NET)
    assert profit_of([sold], text).profit == pln("50")
    for wrong in ("net", "BRUTTO"):
        with pytest.raises(ValueError, match="is not a valid"):
            totals_of([sold], cast("Any", wrong))
        with pytest.raises(ValueError, match="is not a valid"):
            line(entered_as=wrong)


def test_line_shows_both_prices_of_one_piece_after_the_discount() -> None:
    sold = line("200.00", quantity=Decimal(2), discount_percent=Decimal("12.5"))

    (by_net,), (by_gross,) = (totals_of([sold], basis).lines for basis in Basis)

    assert (by_net.unit_net, by_net.unit_gross, by_net.value) == (
        pln("175.00"),
        pln("215.25"),
        pln("350.00"),
    )
    assert (by_gross.unit_net, by_gross.unit_gross, by_gross.value) == (
        pln("175.00"),
        pln("215.25"),
        pln("430.50"),
    )


def test_unknown_profit_is_not_zero() -> None:
    profit = profit_of([line(), line()], Basis.NET)

    assert (profit.profit, profit.margin_percent, profit.unknown_lines) == (None, None, 2)


def test_profit_of_a_gross_line_comes_from_its_whole_value() -> None:
    sold = line("49.99", entered_as=Basis.GROSS, quantity=Decimal(3), purchase="40.00")

    assert profit_of([sold], Basis.GROSS).sale_net == pln("121.93")


def test_cost_counts_a_part_of_a_piece() -> None:
    sold = line("100.00", quantity=Decimal("1.5"), purchase="60.00")

    profit = profit_of([sold], Basis.NET)

    assert (profit.cost_net, profit.profit) == (pln("90"), pln("60"))


def test_tiny_loss_is_not_shown_as_minus_zero() -> None:
    profit = profit_of([line("99999.99", purchase="100000.00")], Basis.NET)

    assert (str(profit.margin_percent), str(profit.markup_percent)) == ("0.00", "0.00")


def test_cost_from_the_price_list_does_not_get_old() -> None:
    service = replace(line(), purchase=Purchase(pln("50.00")))

    assert warnings_of(service, Basis.NET, fresh_since=date.max) == set()


def test_purchase_price_stays_out_of_logs() -> None:
    assert "50.00" not in repr(line(purchase="50.00"))
    with pytest.raises(InvalidPriceError) as caught:
        line(purchase="-50.00")
    assert caught.value.details == {}
