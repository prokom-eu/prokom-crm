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
# why: numbers have no fixed length, so without a sign between two places two offers could read
# the same.
_SEPARATOR = re.compile(r"[/._-]")
_BETWEEN = re.compile(r"[A-Za-z0-9/._-]{0,10}")


class InvalidNumberPatternError(DomainError, code="invalid_number_pattern"):
    """Without one of the four places, or a sign between them, two offers could read the same."""


@dataclass(frozen=True, slots=True)
class NumberPattern:
    text: str

    def __post_init__(self) -> None:
        # Odd ones are the names of the places, even ones the text around them.
        parts = _PLACE.split(self.text)
        around = parts[::2]
        is_right = (
            sorted(parts[1::2]) == _PLACES
            and _BETWEEN.fullmatch("".join(around))
            and all(map(_SEPARATOR.search, around[1:-1]))
        )
        if not is_right:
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
