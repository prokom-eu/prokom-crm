from core.dataclass.classes import DataClass
from core.events.registry import EventType

FILE_ADDED = EventType(
    "file.added",
    version=1,
    # Without the name, which often holds the name of a customer.
    fields=dict.fromkeys(("owner_kind", "owner_id", "media_type", "size"), DataClass.INTERNAL),
    data_class=DataClass.INTERNAL,
)
