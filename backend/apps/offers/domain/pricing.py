"""What an offer costs and what it earns (docs/07 §3, ADR 0003). Only this file counts it.

Margin is a share of the sale, markup is a share of the purchase. They are never the same thing.
"""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, localcontext
from enum import StrEnum
from fractions import Fraction

from core.domain.errors import DomainError
from core.domain.money import CurrencyMismatchError, Money, VatRate

_WHOLE = Decimal(100)
_HUNDREDTH = Decimal("0.01")
_MAX_QUANTITY = Decimal("999999.999")
_MAX_MARKUP = Decimal(10_000)
_QUANTITY_PLACES = 3
_PERCENT_PLACES = 2
# why: an amount has 12 digits, so nothing is lost before the only rounding, at the end.
_PRECISION = 50


class InvalidQuantityError(DomainError, code="invalid_quantity"):
    """Not above zero, too large, or with more than three decimal places."""


class InvalidDiscountError(DomainError, code="invalid_discount"):
    """Not between 0 and 100 percent, or with more than two decimal places."""


class InvalidPriceError(DomainError, code="invalid_price"):
    """A price below zero."""


class InvalidPercentError(DomainError, code="invalid_percent"):
    """A markup or a margin that gives no price."""


class Basis(StrEnum):
    """Which prices are exact in this offer: net for companies, gross for private people."""

    NET = "NET"
    GROSS = "GROSS"


class PriceMethod(StrEnum):
    MARKUP = "MARKUP"
    MARGIN = "MARGIN"


class LineWarning(StrEnum):
    BELOW_PURCHASE = "BELOW_PURCHASE"
    NO_PURCHASE_PRICE = "NO_PURCHASE_PRICE"
    OLD_PURCHASE_PRICE = "OLD_PURCHASE_PRICE"


# why: any warning that compares the price with the cost tells the cost to whoever changes the
# price, to a grosz. A new warning is not here until somebody decides that it does not (S64).
TELLS_NO_COST = frozenset({LineWarning.NO_PURCHASE_PRICE, LineWarning.OLD_PURCHASE_PRICE})


@dataclass(frozen=True, slots=True)
class Purchase:
    """What one piece costs the company, net. For a service it is the cost from the price list."""

    unit_net: Money = field(repr=False)
    # None for a cost that stays in force until somebody changes it, so it never gets old.
    known_since: date | None = None

    def __post_init__(self) -> None:
        _require_price(self.unit_net)


@dataclass(frozen=True, slots=True)
class Line:
    unit_price: Money
    entered_as: Basis
    vat_rate: VatRate
    quantity: Decimal = Decimal(1)
    discount_percent: Decimal = Decimal(0)
    # None means that nobody knows it, which is not the same as a cost of zero.
    # Left out of `repr`, because a line may end up in a log.
    purchase: Purchase | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        # why: a plain "NET" is not `Basis.NET`, and the difference would be a wrong price.
        object.__setattr__(self, "entered_as", Basis(self.entered_as))
        _require_price(self.unit_price)
        if self.purchase and self.purchase.unit_net.currency != self.unit_price.currency:
            raise CurrencyMismatchError(
                left=self.unit_price.currency, right=self.purchase.unit_net.currency
            )
        if self.quantity == 0 or not _is_within(self.quantity, _MAX_QUANTITY, _QUANTITY_PLACES):
            raise InvalidQuantityError(quantity=str(self.quantity))
        if not _is_within(self.discount_percent, _WHOLE, _PERCENT_PLACES):
            raise InvalidDiscountError(percent=str(self.discount_percent))


@dataclass(frozen=True, slots=True)
class RateTotal:
    vat_rate: VatRate
    net: Money
    vat: Money
    gross: Money


@dataclass(frozen=True, slots=True)
class LineTotal:
    """`value` is in the basis of the offer. The unit price in the other form is only to be read."""

    unit_net: Money
    unit_gross: Money
    value: Money


@dataclass(frozen=True, slots=True)
class Totals:
    # In the order of the lines.
    lines: tuple[LineTotal, ...]
    by_rate: tuple[RateTotal, ...]
    net: Money
    vat: Money
    gross: Money


@dataclass(frozen=True, slots=True)
class Profit:
    """Counted from the lines with a known purchase price; `unknown_lines` says how many lack it.

    `sale_net` is the sale of those lines, so it is not the net sum of the offer.
    """

    # Left out of `repr` as a whole: any two of these amounts give the cost away.
    sale_net: Money = field(repr=False)
    cost_net: Money = field(repr=False)
    # None when no line has a purchase price: unknown is not zero.
    profit: Money | None = field(repr=False)
    margin_percent: Decimal | None = field(repr=False)
    markup_percent: Decimal | None = field(repr=False)
    unknown_lines: int = field(repr=False)


def totals_of(lines: Sequence[Line], basis: Basis) -> Totals:
    basis, currency = Basis(basis), _currency_of(lines)
    shown = tuple(_line_total(line, basis) for line in lines)
    groups: defaultdict[VatRate, list[Money]] = defaultdict(list)
    for line, total in zip(lines, shown, strict=True):
        groups[line.vat_rate].append(total.value)
    by_rate = tuple(
        _rate_total(rate, _sum(groups[rate], currency), basis)
        for rate in sorted(groups, key=lambda rate: (-rate.percent, rate.code))
    )
    return Totals(
        lines=shown,
        by_rate=by_rate,
        net=_sum((one.net for one in by_rate), currency),
        vat=_sum((one.vat for one in by_rate), currency),
        gross=_sum((one.gross for one in by_rate), currency),
    )


def profit_of(lines: Sequence[Line], basis: Basis) -> Profit:
    basis, currency = Basis(basis), _currency_of(lines)
    known = [(line, line.purchase) for line in lines if line.purchase]
    sale = _sum((_line_net(line, basis) for line, _ in known), currency)
    cost = _sum((purchase.unit_net * line.quantity for line, purchase in known), currency)
    profit = sale - cost
    return Profit(
        sale_net=sale,
        cost_net=cost,
        profit=profit if known or not lines else None,
        margin_percent=_percent_of(profit, sale),
        markup_percent=_percent_of(profit, cost),
        unknown_lines=len(lines) - len(known),
    )


def price_from_purchase(unit_net: Money, method: PriceMethod, percent: Decimal) -> Money:
    """Net price of one piece. Purchase 100: markup 10% gives 110.00, margin 10% gives 111.11."""
    _require_price(unit_net)
    method = PriceMethod(method)
    if not _is_within(percent, _MAX_MARKUP, _PERCENT_PLACES):
        raise InvalidPercentError(percent=str(percent))
    if method is PriceMethod.MARKUP:
        return _scaled(unit_net, _WHOLE + percent, _WHOLE)
    if percent >= _WHOLE:
        raise InvalidPercentError(percent=str(percent))
    return _scaled(unit_net, _WHOLE, _WHOLE - percent)


def warnings_of(line: Line, basis: Basis, *, fresh_since: date) -> set[LineWarning]:
    """For the author and the owner, never for the customer. Warnings do not block anything."""
    if line.purchase is None:
        return {LineWarning.NO_PURCHASE_PRICE}
    warnings = set()
    if _line_total(line, Basis(basis)).unit_net.amount < line.purchase.unit_net.amount:
        warnings.add(LineWarning.BELOW_PURCHASE)
    if line.purchase.known_since and line.purchase.known_since < fresh_since:
        warnings.add(LineWarning.OLD_PURCHASE_PRICE)
    return warnings


def _unit_price(line: Line, basis: Basis) -> Money:
    """The discount comes first, from the price that the person typed."""
    price = _scaled(line.unit_price, _WHOLE - line.discount_percent, _WHOLE)
    if line.entered_as is basis:
        return price
    if basis is Basis.NET:
        return _as_net(price, line, Basis.GROSS)
    return _as_gross(price, line, Basis.NET)


def _line_total(line: Line, basis: Basis) -> LineTotal:
    price = _unit_price(line, basis)
    return LineTotal(
        unit_net=_as_net(price, line, basis),
        unit_gross=_as_gross(price, line, basis),
        value=price * line.quantity,
    )


def _line_net(line: Line, basis: Basis) -> Money:
    return _as_net(_line_total(line, basis).value, line, basis)


def _as_net(value: Money, line: Line, basis: Basis) -> Money:
    if basis is Basis.NET:
        return value
    return _scaled(value, _WHOLE, _WHOLE + line.vat_rate.percent)


def _as_gross(value: Money, line: Line, basis: Basis) -> Money:
    if basis is Basis.GROSS:
        return value
    return _scaled(value, _WHOLE + line.vat_rate.percent, _WHOLE)


def _rate_total(rate: VatRate, value: Money, basis: Basis) -> RateTotal:
    if basis is Basis.NET:
        vat = _scaled(value, rate.percent, _WHOLE)
        return RateTotal(rate, net=value, vat=vat, gross=value + vat)
    vat = _scaled(value, rate.percent, _WHOLE + rate.percent)
    return RateTotal(rate, net=value - vat, vat=vat, gross=value)


def _scaled(money: Money, part: Decimal, whole: Decimal) -> Money:
    """`money * part / whole`, rounded once."""
    with localcontext(prec=_PRECISION):
        return Money(money.amount * part / whole, money.currency)


def _percent_of(part: Money, whole: Money) -> Decimal | None:
    if not whole.amount:
        return None
    with localcontext(prec=_PRECISION):
        # Adding zero turns "-0.00" into "0.00", as in `Money`.
        return (part.amount * _WHOLE / whole.amount).quantize(_HUNDREDTH, ROUND_HALF_UP) + 0


def _sum(values: Iterable[Money], currency: str) -> Money:
    return sum(values, start=Money(Decimal(0), currency))


def _currency_of(lines: Sequence[Line]) -> str:
    return lines[0].unit_price.currency if lines else Money(Decimal(0)).currency


def _is_within(value: Decimal, maximum: Decimal, places: int) -> bool:
    _require_decimal(value)
    if not value.is_finite() or not 0 <= value <= maximum:
        return False
    return Fraction(10**places * Fraction(value)).denominator == 1


def _require_decimal(value: object) -> None:
    # why: a float has already lost the exact value.
    if not isinstance(value, Decimal):
        raise TypeError(type(value))


def _require_price(price: Money) -> None:
    if price.amount < 0:
        # why: no amount in the error, because it may be the purchase price.
        raise InvalidPriceError
