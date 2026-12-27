from datetime import timedelta

import pytest

from core.auth.domain.attempts import AttemptLimit, Attempts
from core.auth.tests.builders import NOW

LIMIT = AttemptLimit(count=6, period=timedelta(minutes=15))


def after(attempts: int) -> Attempts:
    state: Attempts | None = None
    for _ in range(attempts):
        state = LIMIT.next(state, NOW)
    assert state is not None
    return state


def test_first_attempts_do_not_block() -> None:
    assert after(5).blocked_until is None


def test_sixth_attempt_blocks_the_next_one() -> None:
    state = after(6)

    assert state.blocked_until == NOW + timedelta(minutes=15)
    assert LIMIT.is_blocked(state, NOW)


@pytest.mark.parametrize(("seconds", "blocked"), [(899, True), (900, False)])
def test_block_ends_after_the_set_time(seconds: int, blocked: bool) -> None:
    assert LIMIT.is_blocked(after(6), NOW + timedelta(seconds=seconds)) is blocked


def test_counting_starts_again_after_the_block() -> None:
    state = LIMIT.next(after(6), NOW + timedelta(minutes=15))

    assert state == Attempts(count=1, window_started=NOW + timedelta(minutes=15))


def test_a_few_mistakes_spread_over_the_day_do_not_block() -> None:
    state = LIMIT.next(after(5), NOW + timedelta(minutes=15))

    assert state.count == 1
