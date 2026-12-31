"""The log cannot be cleaned, so it never carries the content, only the names of its fields."""

from core.dataclass.classes import DataClass
from core.events.registry import EventType


def _event(name: str, *fields: str) -> EventType:
    return EventType(
        name,
        version=1,
        fields=dict.fromkeys(fields, DataClass.INTERNAL),
        data_class=DataClass.INTERNAL,
    )


PROPOSAL_MADE = _event("proposal.made", "action", "author")
PROPOSAL_ACCEPTED = _event("proposal.accepted", "action", "corrected", "result_id")
PROPOSAL_REJECTED = _event("proposal.rejected", "action")

EVENTS = (PROPOSAL_MADE, PROPOSAL_ACCEPTED, PROPOSAL_REJECTED)
