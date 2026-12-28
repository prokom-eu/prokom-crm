"""How long a computer left alone stays logged in. The owner may change it, but not turn it off."""

from datetime import timedelta

from core.domain.clock import Clock
from core.settings.application.queries import current
from core.settings.registry import SettingKey, whole_number

_SHORTEST, _LONGEST = 15, 720

IDLE_MINUTES = SettingKey(
    key="session.idle_minutes",
    description="Po ilu minutach bezczynności system wylogowuje",
    start=120,
    read=whole_number(_SHORTEST, _LONGEST),
)


def idle_time(clock: Clock) -> timedelta:
    return timedelta(minutes=current(IDLE_MINUTES, clock))
