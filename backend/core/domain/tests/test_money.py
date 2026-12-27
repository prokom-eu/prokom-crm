from datetime import date
from decimal import ROUND_DOWN, Decimal, localcontext

import pytest

from core.domain.money import (
    VAT_RATES,
    CurrencyMismatchError,
    InvalidAmountError,
    InvalidCurrencyError,
    InvalidVatRateError,
    Money,
    UnknownVatRateError,
    VatRate,
    vat_rate_on,
)


def pln(amount: str) -> Money:
    return Money(Decimal(amount))


@pytest.mark.parametrize(
    ("given", "kept"),
    [
        ("10", "10.00"),
        ("0.004", "0.00"),
        ("0.005", "0.01"),
        ("2.675", "2.68"),
        ("1.005", "1.01"),
        ("1.015", "1.02"),
        ("-1.005", "-1.01"),
        ("-0.001", "0.00"),
        ("1E+3", "1000.00"),
    ],
)
def test_amount_is_kept_in_whole_groszy_with_halves_rounded_up(given: str, kept: str) -> None:
    assert str(pln(given).amount) == kept


def test_rounding_ignores_the_settings_of_the_surrounding_code() -> None:
    with localcontext(prec=3, rounding=ROUND_DOWN):
        assert pln("12345.675").amount == Decimal("12345.68")
        assert pln("9999999999.99").amount == Decimal("9999999999.99")
        assert (pln("12345.67") + pln("0.01")).amount == Decimal("12345.68")
        assert (pln("12345.67") - pln("0.01")).amount == Decimal("12345.66")
        assert (pln("33.33") * Decimal("12.345")).amount == Decimal("411.46")


@pytest.mark.parametrize("amount", [1.1, 1, True, "1.10", None])
def test_only_a_decimal_becomes_money(amount: object) -> None:
    with pytest.raises(TypeError):
        Money(amount)  # type: ignore[arg-type]  # why: the test breaks the rule on purpose


@pytest.mark.parametrize(
    "amount", ["NaN", "sNaN", "Infinity", "-Infinity", "10000000000", "1E+40", "1E+1000000"]
)
def test_amount_that_the_database_cannot_hold_is_rejected(amount: str) -> None:
    with pytest.raises(InvalidAmountError) as caught:
        pln(amount)

    assert caught.value.details == {"amount": str(Decimal(amount))}


def test_largest_amount_that_the_database_holds_is_accepted() -> None:
    assert pln("9999999999.99").amount == Decimal("9999999999.99")


@pytest.mark.parametrize("currency", ["", "pln", "ZŁ", "PLNN", "PLN\n"])
def test_currency_must_be_a_three_letter_code(currency: str) -> None:
    with pytest.raises(InvalidCurrencyError):
        Money(Decimal(1), currency)


def test_money_is_in_zloty_unless_told_otherwise() -> None:
    assert pln("1").currency == "PLN"


def test_same_amounts_in_one_currency_are_equal() -> None:
    assert pln("1.5") == pln("1.50")
    assert pln("1") != Money(Decimal(1), "EUR")


def test_adding_and_subtracting_in_one_currency() -> None:
    assert pln("0.10") + pln("0.20") == pln("0.30")
    assert pln("95.00") - pln("100.00") == pln("-5.00")


def test_result_stays_in_the_currency_of_the_price() -> None:
    euro = Money(Decimal(10), "EUR")

    assert euro + euro == Money(Decimal(20), "EUR")
    assert euro - euro == Money(Decimal(0), "EUR")
    assert euro * 2 == Money(Decimal(20), "EUR")
    assert euro / 2 == Money(Decimal(5), "EUR")


def test_two_currencies_cannot_be_added_or_subtracted() -> None:
    euro = Money(Decimal(1), "EUR")

    with pytest.raises(CurrencyMismatchError) as caught:
        pln("1") + euro
    with pytest.raises(CurrencyMismatchError):
        pln("1") - euro

    assert caught.value.details == {"left": "PLN", "right": "EUR"}


@pytest.mark.parametrize(
    ("price", "quantity", "value"),
    [
        ("33.33", Decimal(3), "99.99"),
        ("19.99", Decimal("2.5"), "49.98"),
        ("0.33", Decimal("1.500"), "0.50"),
        ("100.00", 2, "200.00"),
        ("100.00", Decimal(0), "0.00"),
    ],
)
def test_price_times_quantity_is_rounded_to_groszy(
    price: str, quantity: Decimal | int, value: str
) -> None:
    assert pln(price) * quantity == pln(value)


@pytest.mark.parametrize("quantity", [1.5, True, "2", pln("2")])
def test_price_is_multiplied_only_by_an_exact_number(quantity: object) -> None:
    with pytest.raises(TypeError):
        pln("10") * quantity  # type: ignore[operator]  # why: the test breaks the rule on purpose


def test_multiplying_by_not_a_number_is_rejected() -> None:
    with pytest.raises(InvalidAmountError):
        pln("10") * Decimal("NaN")


@pytest.mark.parametrize(
    ("price", "divisor", "value"),
    [
        # A 12% margin: multiplying by 1 / 0.88 gives a grosz less.
        ("1100.11", Decimal("0.88"), "1250.13"),
        ("1849.00", Decimal("1.23"), "1503.25"),
        ("10.00", 3, "3.33"),
        ("-0.01", 2, "-0.01"),
    ],
)
def test_divided_price_is_rounded_to_groszy(price: str, divisor: Decimal | int, value: str) -> None:
    assert pln(price) / divisor == pln(value)


@pytest.mark.parametrize("price", ["10", "0"])
def test_dividing_by_zero_is_rejected(price: str) -> None:
    with pytest.raises(InvalidAmountError):
        pln(price) / 0


@pytest.mark.parametrize("divisor", [1.5, True, "2", pln("2")])
def test_price_is_divided_only_by_an_exact_number(divisor: object) -> None:
    with pytest.raises(TypeError):
        pln("10") / divisor  # type: ignore[operator]  # why: the test breaks the rule on purpose


@pytest.mark.parametrize("other", [1, Decimal(1), 1.0])
def test_plain_number_cannot_be_added_to_money(other: object) -> None:
    with pytest.raises(TypeError):
        pln("1") + other  # type: ignore[operator]  # why: the test breaks the rule on purpose
    with pytest.raises(TypeError):
        pln("1") - other  # type: ignore[operator]  # why: the test breaks the rule on purpose


@pytest.mark.parametrize(
    ("code", "percent"), [("23", 23), ("8", 8), ("5", 5), ("0", 0), ("zw", 0), ("np", 0)]
)
def test_rate_in_force_is_found_by_its_code(code: str, percent: int) -> None:
    rate = vat_rate_on(code, date(2027, 1, 14))

    assert (rate.code, rate.percent) == (code, Decimal(percent))


def test_exempt_sale_is_not_a_zero_rate() -> None:
    day = date(2027, 1, 14)

    assert vat_rate_on("zw", day) != vat_rate_on("0", day)


@pytest.mark.parametrize(
    ("code", "day"),
    [("22", date(2027, 1, 14)), ("ZW", date(2027, 1, 14)), ("23", date(2010, 12, 31))],
)
def test_rate_that_is_not_in_force_is_rejected(code: str, day: date) -> None:
    with pytest.raises(UnknownVatRateError) as caught:
        vat_rate_on(code, day)

    assert caught.value.details == {"rate_code": code, "day": day}


@pytest.mark.parametrize("rate", VAT_RATES)
def test_only_one_rate_with_a_code_is_in_force(rate: VatRate) -> None:
    """A forgotten `valid_to` in the old entry would silently keep the old percentage."""
    in_force = [other for other in VAT_RATES if other.code == rate.code]

    assert [other for other in in_force if other.is_in_force(rate.valid_from)] == [rate]


def test_rate_may_reach_one_hundred_percent_and_last_one_day() -> None:
    day = date(2027, 1, 1)

    assert VatRate("x", Decimal(100), valid_from=day, valid_to=day).is_in_force(day)


def test_rate_is_in_force_from_its_first_to_its_last_day() -> None:
    rate = VatRate("7", Decimal(7), valid_from=date(2027, 1, 1), valid_to=date(2027, 12, 31))

    in_force = [
        rate.is_in_force(day)
        for day in (date(2026, 12, 31), date(2027, 1, 1), date(2027, 12, 31), date(2028, 1, 1))
    ]

    assert in_force == [False, True, True, False]


@pytest.mark.parametrize("percent", ["-1", "100.01", "NaN"])
def test_rate_must_be_a_real_percentage(percent: str) -> None:
    with pytest.raises(InvalidVatRateError):
        VatRate("x", Decimal(percent), valid_from=date(2027, 1, 1))


def test_rate_given_as_float_is_rejected() -> None:
    with pytest.raises(TypeError):
        VatRate("8", 8.0, valid_from=date(2027, 1, 1))  # type: ignore[arg-type]  # why: on purpose


def test_rate_cannot_end_before_it_starts() -> None:
    with pytest.raises(InvalidVatRateError):
        VatRate("8", Decimal(8), valid_from=date(2027, 1, 2), valid_to=date(2027, 1, 1))
