from datetime import UTC, datetime, timedelta

import pytest

from core.calendar.clock import FixedClock, SystemClock
from core.domain.clock import Clock, NaiveDatetimeError


def test_system_clock_tells_the_present_moment_with_its_zone() -> None:
    clock: Clock = SystemClock()

    before = datetime.now(UTC)  # noqa: TID251 why: compared with the real time
    now = clock.now()

    assert before <= now <= datetime.now(UTC)  # noqa: TID251 why: as above
    assert now.utcoffset() == timedelta(0)


def test_fixed_clock_stands_still() -> None:
    moment = datetime(2027, 1, 14, 9, 30, tzinfo=UTC)
    clock: Clock = FixedClock(moment)

    assert [clock.now(), clock.now()] == [moment, moment]


def test_fixed_clock_without_a_zone_is_rejected() -> None:
    with pytest.raises(NaiveDatetimeError):
        FixedClock(datetime(2027, 1, 14, 9, 30))  # noqa: DTZ001 why: the test breaks the rule
