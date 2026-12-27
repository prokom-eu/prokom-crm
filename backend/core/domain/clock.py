"""Port of time (docs/05 §7): rules receive a clock instead of asking the system for the time."""

from datetime import datetime
from typing import Protocol


class Clock(Protocol):
    def now(self) -> datetime:
        """The present moment, always with a time zone."""


class NaiveDatetimeError(ValueError):
    """A moment without a time zone could mean two different hours."""


def require_zone(moment: datetime) -> None:
    if moment.utcoffset() is None:
        raise NaiveDatetimeError(moment)
