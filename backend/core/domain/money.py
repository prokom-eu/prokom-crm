"""Money and VAT rates (docs/05 §8). Offer rules built on them live in apps/offers/domain."""

import re
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Context, Decimal

from core.domain.errors import DomainError

_GROSZ = Decimal("0.01")
_CURRENCY = re.compile(r"[A-Z]{3}")
_FULL_PERCENT = Decimal(100)
# NUMERIC(12,2), docs/04 §1.
_MAX_AMOUNT = Decimal("9999999999.99")
# why: the global context may be changed by other code; money always counts the same way.
# Without traps a wrong number becomes NaN, which Money rejects with its own error.
_CONTEXT = Context(prec=50, rounding=ROUND_HALF_UP, traps=[])


class InvalidAmountError(DomainError, code="invalid_amount"):
    """Not a finite number, or more than the database can hold."""


class InvalidCurrencyError(DomainError, code="invalid_currency"):
    """Not a three-letter ISO 4217 code."""


class CurrencyMismatchError(DomainError, code="currency_mismatch"):
    """Two currencies met in one calculation."""


class InvalidVatRateError(DomainError, code="invalid_vat_rate"):
    """The percentage or the period of a rate makes no sense."""


class UnknownVatRateError(DomainError, code="unknown_vat_rate"):
    """No rate with this code is in force on this day."""


def _require_decimal(value: object) -> None:
    # why: a float has already lost the exact value, e.g. 1.1 + 2.2 is not 3.3.
    if not isinstance(value, Decimal):
        raise TypeError(type(value))


def _is_exact(number: object) -> bool:
    return isinstance(number, Decimal | int) and not isinstance(number, bool)


@dataclass(frozen=True, slots=True)
class Money:
    """An amount in whole groszy; halves are rounded away from zero."""

    amount: Decimal
    currency: str = "PLN"

    def __post_init__(self) -> None:
        _require_decimal(self.amount)
        if not self.amount.is_finite() or not -_MAX_AMOUNT <= self.amount <= _MAX_AMOUNT:
            raise InvalidAmountError(amount=str(self.amount))
        if not _CURRENCY.fullmatch(self.currency):
            raise InvalidCurrencyError(currency=self.currency)
        rounded = _CONTEXT.quantize(self.amount, _GROSZ)
        # why: adding zero turns "-0.00" into "0.00", which nobody wants to see on an offer.
        object.__setattr__(self, "amount", _CONTEXT.add(rounded, 0))

    def __add__(self, other: Money) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        self._require_same_currency(other)
        return Money(_CONTEXT.add(self.amount, other.amount), self.currency)

    def __sub__(self, other: Money) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        self._require_same_currency(other)
        return Money(_CONTEXT.subtract(self.amount, other.amount), self.currency)

    def __mul__(self, quantity: Decimal | int) -> Money:
        if not _is_exact(quantity):
            return NotImplemented
        return Money(_CONTEXT.multiply(self.amount, quantity), self.currency)

    def __truediv__(self, divisor: Decimal | int) -> Money:
        """Use this for margins and VAT: multiplying by `1 / x` rounds twice and loses a grosz."""
        if not _is_exact(divisor):
            return NotImplemented
        return Money(_CONTEXT.divide(self.amount, divisor), self.currency)

    def _require_same_currency(self, other: Money) -> None:
        if self.currency != other.currency:
            raise CurrencyMismatchError(left=self.currency, right=other.currency)


@dataclass(frozen=True, slots=True)
class VatRate:
    """A rate with its period. `zw` (exempt) and `np` (outside VAT) count as 0% but are not `0`."""

    code: str
    percent: Decimal
    valid_from: date
    valid_to: date | None = None

    def __post_init__(self) -> None:
        _require_decimal(self.percent)
        if not self.percent.is_finite() or not 0 <= self.percent <= _FULL_PERCENT:
            raise InvalidVatRateError(rate_code=self.code, percent=str(self.percent))
        if self.valid_to is not None and self.valid_to < self.valid_from:
            raise InvalidVatRateError(
                rate_code=self.code, valid_from=self.valid_from, valid_to=self.valid_to
            )

    def is_in_force(self, day: date) -> bool:
        return self.valid_from <= day and (self.valid_to is None or day <= self.valid_to)


# The present set of rates starts in 2011; the system holds no older documents.
_SINCE = date(2011, 1, 1)
# A changed rate is a new entry; the old one gets `valid_to`, so old documents keep their rate.
VAT_RATES = (
    VatRate("23", Decimal(23), _SINCE),
    VatRate("8", Decimal(8), _SINCE),
    VatRate("5", Decimal(5), _SINCE),
    VatRate("0", Decimal(0), _SINCE),
    VatRate("zw", Decimal(0), _SINCE),
    VatRate("np", Decimal(0), _SINCE),
)


def vat_rate_on(code: str, day: date) -> VatRate:
    for rate in VAT_RATES:
        if rate.code == code and rate.is_in_force(day):
            return rate
    raise UnknownVatRateError(rate_code=code, day=day)
