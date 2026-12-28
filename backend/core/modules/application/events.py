from core.dataclass.classes import DataClass
from core.events.registry import EventType

MODULE_SWITCHED = EventType(
    "module.switched",
    version=1,
    # `person`: whose switch it is; empty for the whole company.
    fields=dict.fromkeys(("module", "person", "enabled"), DataClass.INTERNAL),
    data_class=DataClass.INTERNAL,
)
