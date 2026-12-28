from core.dataclass.classes import DataClass
from core.events.registry import EventType

FEEDBACK_SENT = EventType("feedback.sent", version=1, fields={}, data_class=DataClass.INTERNAL)
