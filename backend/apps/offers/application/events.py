"""The log cannot be cleaned, so events never carry prices, costs or what somebody wrote."""

from core.dataclass.classes import DataClass
from core.events.registry import EventType


def _event(name: str, *fields: str) -> EventType:
    return EventType(
        name,
        version=1,
        fields=dict.fromkeys(fields, DataClass.INTERNAL),
        data_class=DataClass.INTERNAL,
    )


OFFER_CREATED = _event("offer.created", "kind", "line", "number", "copied_from")
# `undone`: what has changed in an approved offer, so it needs another approval.
VERSION_CHANGED = _event("offer.version.changed", "version", "undone")
VERSION_SENT = _event("offer.version.sent", "version", "kind", "approval")
VERSION_ADDED = _event("offer.version.added", "version")
APPROVAL_ASKED = _event("offer.approval.asked", "version")
APPROVAL_WITHDRAWN = _event("offer.approval.withdrawn", "version")
OFFER_APPROVED = _event("offer.approved", "version", "as_deputy")
OFFER_RETURNED = _event("offer.returned", "version", "as_deputy")
DEPUTY_SET = _event("offer.deputy.set", "person_id", "first_day", "last_day")
DEPUTY_ENDED = _event("offer.deputy.ended", "person_id")
OFFER_ACCEPTED = _event("offer.accepted", "version", "variant_id")
OFFER_REJECTED = _event("offer.rejected", "version")
OFFER_EXPIRED = _event("offer.expired", "version")

EVENTS = (
    OFFER_CREATED,
    VERSION_CHANGED,
    VERSION_SENT,
    VERSION_ADDED,
    APPROVAL_ASKED,
    APPROVAL_WITHDRAWN,
    OFFER_APPROVED,
    OFFER_RETURNED,
    DEPUTY_SET,
    DEPUTY_ENDED,
    OFFER_ACCEPTED,
    OFFER_REJECTED,
    OFFER_EXPIRED,
)
