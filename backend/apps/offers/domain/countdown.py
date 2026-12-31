"""How much time the owner of the company still has to decide (docs/07 §3)."""

from bisect import bisect_right
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum


class Step(StrEnum):
    """In the order in which they come."""

    ASKED = "ASKED"
    HALF = "HALF"
    SOON = "SOON"
    LAST = "LAST"
    OVERDUE = "OVERDUE"


@dataclass(frozen=True, slots=True)
class Reached:
    """`count` says which reminder after the deadline it is."""

    step: Step
    count: int = 0

    @property
    def order(self) -> tuple[int, int]:
        return [*Step].index(self.step), self.count


@dataclass(frozen=True, slots=True, kw_only=True)
class Countdown:
    asked_at: datetime
    due_at: datetime
    # The moment when this many minutes of work have passed.
    working: Callable[[datetime, int], datetime]
    # The customer has given the hour, so it comes also when nobody works.
    is_exact: bool
    # Minutes before the deadline, and between the reminders after it.
    soon: int
    last: int
    every: int

    def reached(self, now: datetime) -> Reached:
        """Only the last one, so the steps that have passed together make one message."""
        if now >= self.due_at:
            passed = _count(
                self.due_at,
                now,
                lambda one: self.working(self.due_at, one * self.every),
                minutes=self.every,
            )
            return Reached(Step.OVERDUE, passed)
        done = [step for step, minute in self._minutes() if self._after(minute) <= now]
        return Reached(done[-1] if done else Step.ASKED)

    def _minutes(self) -> list[tuple[Step, int]]:
        total = _count(self.asked_at, self.due_at, self._after)
        soon, last = max(total - self.soon, 0), max(total - self.last, 0)
        # In a short time the half would come after the more urgent one, so it says nothing.
        half = [(Step.HALF, total // 2)] if total // 2 < min(soon, last) else []
        return [*half, (Step.SOON, min(soon, last)), (Step.LAST, last)]

    def _after(self, minutes: int) -> datetime:
        if self.is_exact:
            return self.asked_at + timedelta(minutes=minutes)
        return self.working(self.asked_at, minutes)


def _count(
    start: datetime, end: datetime, moment: Callable[[int], datetime], *, minutes: int = 1
) -> int:
    """The largest number whose moment has come by the end; each one takes so many minutes."""
    most = max((end - start) // timedelta(minutes=minutes), 0)
    return bisect_right(range(most + 1), end, key=moment) - 1
