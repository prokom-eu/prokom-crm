"""Public holidays in Poland. The library knows the movable feasts and the changes of the law."""

from datetime import date
from functools import lru_cache

from holidays import country_holidays


@lru_cache(maxsize=32)
def polish_holidays(year: int) -> frozenset[date]:
    return frozenset(country_holidays("PL", years=year))
