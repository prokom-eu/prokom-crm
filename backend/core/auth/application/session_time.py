"""How long a computer left alone stays logged in. The owner may change it, but not turn it off."""

from datetime import timedelta

import structlog

from core.settings.application.queries import current
from core.settings.registry import SettingKey, StoredSettingError, whole_number

logger = structlog.get_logger(__name__)

_SHORTEST = 15
# why: well below the 12 hours of a whole day, or there would be no limit at all.
_LONGEST = 240

IDLE_MINUTES = SettingKey(
    key="session.idle_minutes",
    description="Po ilu minutach bezczynności system wylogowuje",
    start=120,
    read=whole_number(_SHORTEST, _LONGEST),
)


def idle_time() -> timedelta:
    try:
        minutes = current(IDLE_MINUTES)
    except StoredSettingError:
        # why: an error would lock out everybody, also the owner who could repair the value.
        logger.error("setting_does_not_fit_the_code", key=IDLE_MINUTES.key)  # noqa: TRY400 why: the traceback would show the value
        minutes = _SHORTEST
    return timedelta(minutes=minutes)
