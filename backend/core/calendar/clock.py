"""Clocks behind the `Clock` port."""

from dataclasses import dataclass
from datetime import datetime

from django.utils import timezone

from core.domain.clock import require_zone


class SystemClock:
    """The only place that reads the system time."""

    def now(self) -> datetime:
        return timezone.now()  # noqa: TID251 why: this is the one place


@dataclass(frozen=True, slots=True)
class FixedClock:
    """Stands still, for tests."""

    moment: datetime

    def __post_init__(self) -> None:
        require_zone(self.moment)

    def now(self) -> datetime:
        return self.moment
