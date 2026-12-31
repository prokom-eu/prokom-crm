"""The log cannot be cleaned, so events never carry the title, the next step or the name."""

from core.dataclass.classes import DataClass
from core.events.registry import EventType


def _event(name: str, *fields: str) -> EventType:
    return EventType(
        name,
        version=1,
        fields=dict.fromkeys(fields, DataClass.INTERNAL),
        data_class=DataClass.INTERNAL,
    )


CASE_CREATED = _event("case.created", "line", "kind", "stage_id", "owner_id", "source", "answer_by")
CASE_CHANGED = _event("case.changed", "fields", "customer_id", "stage_id")
CASE_ASSIGNED = _event("case.assigned", "owner_id")
STAGE_CHANGED = _event("case.stage.changed", "stage_id", "confirmed")
NEXT_STEP_SET = _event("case.next_step.set", "at")
CASE_ANSWERED = _event("case.answered", "answered_at")
ANSWER_MISSED = _event("case.answer_missed", "answer_by")
CASE_CLOSED = _event("case.closed", "outcome", "reason_id")
CASE_REOPENED = _event("case.reopened", "outcome", "reason_id", "owner_id", "stage_id")

EVENTS = (
    CASE_CREATED,
    CASE_CHANGED,
    CASE_ASSIGNED,
    STAGE_CHANGED,
    NEXT_STEP_SET,
    CASE_ANSWERED,
    ANSWER_MISSED,
    CASE_CLOSED,
    CASE_REOPENED,
)
