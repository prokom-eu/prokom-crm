"""When too many attempts block the next ones (docs/05 §1)."""

from dataclasses import dataclass, replace
from datetime import datetime, timedelta


@dataclass(frozen=True, slots=True)
class Attempts:
    count: int
    window_started: datetime
    blocked_until: datetime | None = None


@dataclass(frozen=True, slots=True)
class AttemptLimit:
    """`count` attempts within `period` block further ones for another `period`."""

    count: int
    period: timedelta

    def is_blocked(self, attempts: Attempts, now: datetime) -> bool:
        return attempts.blocked_until is not None and now < attempts.blocked_until

    def next(self, previous: Attempts | None, now: datetime) -> Attempts:
        if previous is None or self._is_over(previous, now):
            attempts = Attempts(count=1, window_started=now)
        else:
            attempts = replace(previous, count=previous.count + 1)
        if attempts.count < self.count:
            return attempts
        return replace(attempts, blocked_until=now + self.period)

    def _is_over(self, attempts: Attempts, now: datetime) -> bool:
        return now >= (attempts.blocked_until or attempts.window_started + self.period)
