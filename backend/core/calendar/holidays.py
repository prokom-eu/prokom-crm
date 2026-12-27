"""Public holidays in Poland. The library knows the movable feasts and the changes of the law."""

from datetime import date
from functools import lru_cache

from holidays import country_holidays

from core.domain.errors import DomainError


class UnknownHolidaysError(DomainError, code="unknown_holidays"):
    """The library does not cover this year and would report no holidays at all."""


@lru_cache(maxsize=32)
def polish_holidays(year: int) -> frozenset[date]:
    known = country_holidays("PL", years=year)
    # why: this also ends the count of an absurdly distant deadline.
    if not known.start_year <= year <= known.end_year:
        raise UnknownHolidaysError(year=year)
    return frozenset(known)
