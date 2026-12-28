from core.dataclass.classes import DataClass
from core.events.registry import EventType

_SECRET = DataClass.NEVER_FOR_AI

MODULE_SWITCHED = EventType(
    "module.switched",
    version=1,
    # `person`: whose switch it is; empty for the whole company. `also_off_for`: people who had
    # the module turned on for themselves and lost it together with the company.
    fields=dict.fromkeys(("module", "person", "enabled", "also_off_for"), _SECRET),
    data_class=_SECRET,
)
