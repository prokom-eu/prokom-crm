from core.dataclass.classes import DataClass
from core.events.registry import EventType

SETTING_CHANGED = EventType(
    "setting.changed",
    version=1,
    # Without the value: the table of settings keeps every one of them.
    fields={"key": DataClass.INTERNAL},
    data_class=DataClass.INTERNAL,
)
