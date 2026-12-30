"""How fast we promise to answer, in working time of the company (docs/06 §2)."""

from datetime import datetime

from core.domain.lines import BusinessLine
from core.settings.application.company import company_calendar
from core.settings.application.queries import current
from core.settings.registry import SettingKey, whole_number

# Eight hours of work: with the hours of the company, the next business day at the same time.
_ONE_DAY = 480
_LONGEST = 20 * _ONE_DAY


def _minutes(name: str, line: str, start: int) -> SettingKey[int]:
    return SettingKey(
        key=f"cases.answer_minutes_{name}",
        description=f"Obiecany czas odpowiedzi w minutach pracy: {line}",
        start=start,
        read=whole_number(1, _LONGEST),
    )


ANSWER_MINUTES = {
    BusinessLine.BUSINESS: _minutes("business", "Biznes", 60),
    BusinessLine.INSTALLATIONS: _minutes("installations", "Instalacje", _ONE_DAY),
    BusinessLine.SOFTWARE: _minutes("software", "Software", _ONE_DAY),
    BusinessLine.SHOPS: _minutes("shops", "Sklepy", _ONE_DAY),
}


def answer_by(line: BusinessLine, reported_at: datetime) -> datetime:
    return company_calendar().add_working_minutes(reported_at, current(ANSWER_MINUTES[line]))
