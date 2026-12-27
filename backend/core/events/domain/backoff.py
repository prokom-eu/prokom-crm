"""When to try again after a failed delivery."""

from datetime import timedelta

_FIRST = timedelta(minutes=1)
_LONGEST = timedelta(hours=6)
# why: 2 ** 9 minutes is already more than the longest pause; a bigger power could overflow.
_DOUBLINGS = 9


def pause_after(attempts: int) -> timedelta:
    """Longer after every attempt, never endless: a delivery is not given up."""
    doubled: int = 2 ** min(attempts - 1, _DOUBLINGS)
    return min(_FIRST * doubled, _LONGEST)
