from core.dataclass.classes import DataClass
from core.events.registry import EventType


def _event(name: str, *fields: str) -> EventType:
    return EventType(
        name,
        version=1,
        fields=dict.fromkeys(fields, DataClass.INTERNAL),
        data_class=DataClass.INTERNAL,
    )


CALL_STARTED = _event("ai.call.started", "purpose", "model")
CALL_FINISHED = _event("ai.call.finished", "state", "cost_usd")

EVENTS = (CALL_STARTED, CALL_FINISHED)
