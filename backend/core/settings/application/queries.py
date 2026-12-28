from datetime import datetime

from django.db.models import Q

from core.domain.clock import Clock
from core.settings.models import Setting
from core.settings.registry import SettingKey


def current[T](setting: SettingKey[T], clock: Clock) -> T:
    return value_at(setting, clock.now())


def value_at[T](setting: SettingKey[T], moment: datetime) -> T:
    """What was valid then, e.g. to count a deadline as people counted it that day."""
    entry = (
        Setting.objects.filter(key=setting.key, valid_from__lte=moment)
        .filter(Q(valid_to=None) | Q(valid_to__gt=moment))
        .first()
    )
    return setting.read(entry.value) if entry else setting.start
