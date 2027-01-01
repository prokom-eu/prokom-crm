"""Rules of offers that the company changes without a programmer (docs/07 §4)."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from apps.offers.domain.numbering import InvalidNumberPatternError, NumberPattern
from apps.offers.domain.states import OfferKind
from core.domain.lines import BusinessLine
from core.settings.application.queries import current
from core.settings.registry import InvalidSettingError, SettingKey, short_text, whole_number

_ONE_YEAR = 365
# The customer taps them, so nothing but one number and one address may stay there.
_ONE_PHONE = re.compile(r"\+?\d(?:[ -]?\d){8,14}", re.ASCII)
_ONE_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", re.ASCII)


def _read_pattern(stored: object) -> NumberPattern:
    if not isinstance(stored, str):
        raise InvalidSettingError(value=stored)
    try:
        return NumberPattern(stored)
    except InvalidNumberPatternError as error:
        raise InvalidSettingError(value=stored) from error


def _empty_or(pattern: re.Pattern[str], longest: int) -> Callable[[object], str]:
    def read(stored: object) -> str:
        text = short_text(longest)(stored)
        if text and not pattern.fullmatch(text):
            raise InvalidSettingError(value=stored)
        return text

    return read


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
_ONE_DAY_OF_WORK = 480
SOON_MINUTES = SettingKey(
    key="offers.decision_soon_minutes",
    description="Ile minut przed terminem pilnie przypomnieć szefowi o ofercie",
    start=15,
    read=whole_number(1, _ONE_DAY_OF_WORK),
)
LAST_MINUTES = SettingKey(
    key="offers.decision_last_minutes",
    description="Ile minut przed terminem zaproponować wysłanie oferty bez szefa",
    start=5,
    read=whole_number(1, _ONE_DAY_OF_WORK),
)
OVERDUE_EVERY = 30
UNSENT_MINUTES = 60
ENDING_DAYS = SettingKey(
    key="offers.ending_days",
    description="Ile dni przed końcem ważności oferty przypomnieć o niej opiekunowi",
    start=3,
    read=whole_number(1, _ONE_YEAR),
)
COMPANY_NAME = SettingKey(
    key="offers.company_name",
    description="Nazwa firmy na ofercie",
    start="PRO-KOM",
    read=short_text(100),
)
# Empty until the company decides what the customer reads here (docs/16, S119).
COMPANY_DETAILS = SettingKey(
    key="offers.company_details",
    description="Adres i NIP firmy na ofercie, każde w osobnym wierszu",
    start="",
    read=short_text(300),
)
COMPANY_PHONE = SettingKey(
    key="offers.company_phone",
    description="Telefon, pod który dzwoni klient z ofertą",
    start="",
    read=_empty_or(_ONE_PHONE, 30),
)
COMPANY_EMAIL = SettingKey(
    key="offers.company_email",
    description="Adres e-mail, na który pisze klient z ofertą",
    start="",
    read=_empty_or(_ONE_EMAIL, 254),
)
LONGEST_MAIL = 5000
_MAIL_PLACES = {"number", "valid_until", "issuer", "company"}


def _read_mail_text(stored: object) -> str:
    text = short_text(LONGEST_MAIL)(stored)
    # A mistyped name would go out to a customer in its braces.
    if not text or set(re.findall(r"{(.*?)}", text)) - _MAIL_PLACES:
        raise InvalidSettingError(value=stored)
    return text


MAIL_TEXTS = {
    line: SettingKey(
        key=f"offers.mail_text_{line.lower()}",
        description=f"Mail z ofertą, {line}: {{number}}, {{valid_until}}, {{issuer}}, {{company}}",
        start=(
            "Dzień dobry,\n\n"
            "w załączniku przesyłamy ofertę {number}. Jest ważna do {valid_until}.\n\n"
            "Jeśli coś jest niejasne albo wolisz inne rozwiązanie, odpisz na tę wiadomość "
            "albo zadzwoń.\n\n"
            "Pozdrawiamy\n{issuer}\n{company}"
        ),
        read=_read_mail_text,
    )
    for line in BusinessLine
}
SETTINGS: tuple[SettingKey[Any], ...] = (
    NUMBER_PATTERN,
    *VALID_DAYS.values(),
    FRESH_COST_DAYS,
    SOON_MINUTES,
    LAST_MINUTES,
    ENDING_DAYS,
    COMPANY_NAME,
    COMPANY_DETAILS,
    COMPANY_PHONE,
    COMPANY_EMAIL,
    *MAIL_TEXTS.values(),
)


@dataclass(frozen=True, slots=True)
class Company:
    """Who the customer buys from and whom they call."""

    name: str
    details: str
    phone: str
    email: str


def company() -> Company:
    return Company(
        current(COMPANY_NAME),
        current(COMPANY_DETAILS),
        current(COMPANY_PHONE),
        current(COMPANY_EMAIL),
    )


def valid_until(kind: OfferKind, today: date) -> date:
    return today + timedelta(days=current(VALID_DAYS[kind]))
