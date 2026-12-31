"""Rules of offers that the company changes without a programmer (docs/07 §4)."""

from datetime import date, timedelta
from typing import Any

from apps.offers.domain.numbering import InvalidNumberPatternError, NumberPattern
from apps.offers.domain.states import OfferKind
from core.settings.application.queries import current
from core.settings.registry import InvalidSettingError, SettingKey, whole_number

_ONE_YEAR = 365


def _read_pattern(stored: object) -> NumberPattern:
    if not isinstance(stored, str):
        raise InvalidSettingError(value=stored)
    try:
        return NumberPattern(stored)
    except InvalidNumberPatternError as error:
        raise InvalidSettingError(value=stored) from error


NUMBER_PATTERN = SettingKey(
    key="offers.number_pattern",
    description="Wzór numeru oferty: {line}, {year}, {month} i {number}, każde raz",
    start=NumberPattern("{line}/{year}/{month}/{number}"),
    read=_read_pattern,
)
VALID_DAYS = {
    OfferKind.FULL: SettingKey(
        key="offers.valid_days_full",
        description="Ważność oferty w dniach",
        start=14,
        read=whole_number(1, _ONE_YEAR),
    ),
    OfferKind.QUICK: SettingKey(
        key="offers.valid_days_quick",
        description="Ważność szybkiej oferty w dniach",
        start=7,
        read=whole_number(1, _ONE_YEAR),
    ),
}
FRESH_COST_DAYS = SettingKey(
    key="offers.fresh_cost_days",
    description="Po ilu dniach cena zakupu w ofercie jest stara",
    start=30,
    read=whole_number(0, _ONE_YEAR),
)
SETTINGS: tuple[SettingKey[Any], ...] = (NUMBER_PATTERN, *VALID_DAYS.values(), FRESH_COST_DAYS)


def valid_until(kind: OfferKind, today: date) -> date:
    return today + timedelta(days=current(VALID_DAYS[kind]))
