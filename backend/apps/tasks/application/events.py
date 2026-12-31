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


TASK_ADDED = _event("task.added", "assignee_id", "due_at", "origin")
TASK_CHANGED = _event("task.changed", "fields", "assignee_id")
TASK_DONE = _event("task.done")
TASK_WITHDRAWN = _event("task.withdrawn", "assignee_id", "due_at")
PROMISE_GIVEN = _event("promise.given", "promised_by", "due_at", "origin")
PROMISE_KEPT = _event("promise.kept")
COMMENT_ADDED = _event("comment.added", "mentioned")

# why here: a reminder waits for it, and offers come later (step 1.14). Their app takes it over;
# registering the name twice fails, so nobody forgets to remove it from here.
OFFER_SENT = _event("offer.version.sent")

EVENTS = (
    OFFER_SENT,
    TASK_ADDED,
    TASK_CHANGED,
    TASK_DONE,
    TASK_WITHDRAWN,
    PROMISE_GIVEN,
    PROMISE_KEPT,
    COMMENT_ADDED,
)
