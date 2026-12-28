from datetime import datetime

from django.db.models import Q

from core.domain.clock import require_zone
from core.settings.models import Setting
from core.settings.registry import InvalidSettingError, SettingKey, StoredSettingError


def current[T](setting: SettingKey[T]) -> T:
    """The newest entry, also when the clock of the server has gone back behind its date."""
    entry = Setting.objects.filter(key=setting.key, valid_to=None).first()
    return _read(setting, entry)


def value_at[T](setting: SettingKey[T], moment: datetime) -> T:
    """What was valid then, e.g. to count a deadline as people counted it that day."""
    require_zone(moment)
    entry = (
        Setting.objects.filter(key=setting.key, valid_from__lte=moment)
        .filter(Q(valid_to=None) | Q(valid_to__gt=moment))
        .first()
    )
    return _read(setting, entry)


def _read[T](setting: SettingKey[T], entry: Setting | None) -> T:
    if entry is None:
        return setting.start
    try:
        return setting.read(entry.value)
    except InvalidSettingError as error:
        raise StoredSettingError(setting.key) from error
