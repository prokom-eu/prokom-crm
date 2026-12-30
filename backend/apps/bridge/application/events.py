from core.dataclass.classes import DataClass
from core.events.registry import EventType


def _event(name: str, *fields: str, data_class: DataClass = DataClass.INTERNAL) -> EventType:
    return EventType(
        name, version=1, fields=dict.fromkeys(fields, data_class), data_class=data_class
    )


CLIENT_ADDED = _event("bridge.client_added", "name")
# Who has access and who tried to get in: an AI model has no business with it.
TOKEN_ISSUED = _event("bridge.token_issued", data_class=DataClass.NEVER_FOR_AI)
TOKEN_WITHDRAWN = _event("bridge.token_withdrawn", data_class=DataClass.NEVER_FOR_AI)
TOKEN_REFUSED = _event("bridge.token_refused", "client_id", data_class=DataClass.NEVER_FOR_AI)
# Numbers only; the records themselves stay in the waiting room.
BATCH_ACCEPTED = _event("bridge.batch_accepted", "kind", "size")
BATCH_REFUSED = _event("bridge.batch_refused", "kind", "format_version", "size", "problem")

EVENTS = (
    CLIENT_ADDED,
    TOKEN_ISSUED,
    TOKEN_WITHDRAWN,
    TOKEN_REFUSED,
    BATCH_ACCEPTED,
    BATCH_REFUSED,
)
