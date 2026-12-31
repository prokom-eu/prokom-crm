"""The log cannot be cleaned, so events never carry what somebody wrote."""

from core.dataclass.classes import DataClass
from core.events.registry import EventType


def _event(name: str, *fields: str) -> EventType:
    return EventType(
        name,
        version=1,
        fields=dict.fromkeys(fields, DataClass.INTERNAL),
        data_class=DataClass.INTERNAL,
    )


DRAFT_SAVED = _event("draft.saved", "waits_today", "captured_at")
DRAFT_CHANGED = _event("draft.changed", "fields")
DRAFT_HANDED_OVER = _event("draft.handed_over", "holder_id")
DRAFT_REMINDER_DUE = _event("draft.reminder_due", "holder_id", "waits_today")
DRAFT_FINISHED = _event("draft.finished", "result_kind", "result_id")
DRAFT_REJECTED = _event("draft.rejected")
DRAFT_REOPENED = _event("draft.reopened", "result_kind", "result_id")

EVENTS = (
    DRAFT_SAVED,
    DRAFT_CHANGED,
    DRAFT_HANDED_OVER,
    DRAFT_REMINDER_DUE,
    DRAFT_FINISHED,
    DRAFT_REJECTED,
    DRAFT_REOPENED,
)
