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
VERSION_CHANGED = _event("offer.version.changed", "version")
VERSION_SENT = _event("offer.version.sent", "version", "kind")
VERSION_ADDED = _event("offer.version.added", "version")
OFFER_ACCEPTED = _event("offer.accepted", "version", "variant_id")
OFFER_REJECTED = _event("offer.rejected", "version")
OFFER_EXPIRED = _event("offer.expired", "version")

EVENTS = (
    OFFER_CREATED,
    VERSION_CHANGED,
    VERSION_SENT,
    VERSION_ADDED,
    OFFER_ACCEPTED,
    OFFER_REJECTED,
    OFFER_EXPIRED,
)
