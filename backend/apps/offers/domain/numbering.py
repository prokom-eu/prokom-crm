"""The number that people read, e.g. BIZ/2027/01/014. The database counts, this file only writes."""

import re
from dataclasses import dataclass
from datetime import date

from core.domain.errors import DomainError
from core.domain.lines import BusinessLine

LINE_CODES = {
    BusinessLine.BUSINESS: "BIZ",
    BusinessLine.INSTALLATIONS: "INS",
    BusinessLine.SOFTWARE: "SOF",
    BusinessLine.SHOPS: "SKL",
}
_PLACES = ["line", "month", "number", "year"]
_PLACE = re.compile(r"\{([^{}]*)\}")
_BETWEEN = re.compile(r"[A-Za-z0-9/._-]{0,10}")


class InvalidNumberPatternError(DomainError, code="invalid_number_pattern"):
    """Without one of the four places two offers could get the same number."""


@dataclass(frozen=True, slots=True)
class NumberPattern:
    text: str

    def __post_init__(self) -> None:
        between = _PLACE.sub("", self.text)
        if sorted(_PLACE.findall(self.text)) != _PLACES or not _BETWEEN.fullmatch(between):
            raise InvalidNumberPatternError(pattern=self.text)

    def write(self, line: BusinessLine, day: date, count: int) -> str:
        """`count` is the place of the offer among those of this line and month."""
        values = {
            "line": LINE_CODES[line],
            "year": f"{day.year:04d}",
            "month": f"{day.month:02d}",
            "number": f"{count:03d}",
        }
        return _PLACE.sub(lambda place: values[place[1]], self.text)
