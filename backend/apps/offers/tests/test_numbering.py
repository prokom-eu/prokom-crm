from datetime import date

import pytest

from apps.offers.domain.numbering import InvalidNumberPatternError, NumberPattern
from core.domain.lines import BusinessLine

DAY = date(2027, 1, 14)
USUAL = "{line}/{year}/{month}/{number}"


@pytest.mark.parametrize(
    ("line", "count", "written"),
    [
        (BusinessLine.BUSINESS, 14, "BIZ/2027/01/014"),
        (BusinessLine.INSTALLATIONS, 1, "INS/2027/01/001"),
        (BusinessLine.SOFTWARE, 999, "SOF/2027/01/999"),
        (BusinessLine.SHOPS, 1000, "SKL/2027/01/1000"),
    ],
)
def test_number_names_the_line_the_month_and_the_place(
    line: BusinessLine, count: int, written: str
) -> None:
    assert NumberPattern(USUAL).write(line, DAY, count) == written


def test_company_may_choose_another_pattern() -> None:
    pattern = NumberPattern("OF-{number}-{month}.{year}-{line}")

    assert pattern.write(BusinessLine.BUSINESS, DAY, 7) == "OF-007-01.2027-BIZ"


@pytest.mark.parametrize(
    "text",
    [
        "",
        "{line}/{year}/{number}",
        "{line}/{line}/{year}/{month}/{number}",
        "{line}/{year}/{month}/{number}/{day}",
        "{line.name}/{year}/{month}/{number}",
        "{line}/{year}/{month}/{number}/{",
        "Numer oferty: {line}/{year}/{month}/{number}",
        "{line}<{year}>{month}/{number}",
        # 100 in January and 1000 in the month "1" would read the same.
        "{line}/{year}/{number}{month}",
        "{line}/{year}/{number}0{month}",
    ],
)
def test_pattern_that_could_repeat_a_number_or_spoil_a_page_is_refused(text: str) -> None:
    with pytest.raises(InvalidNumberPatternError):
        NumberPattern(text)
