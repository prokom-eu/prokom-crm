"""The log cannot be cleaned, so events name the changed fields and never carry their values."""

from core.dataclass.classes import DataClass
from core.events.registry import EventType


def _event(name: str, *fields: str) -> EventType:
    return EventType(
        name,
        version=1,
        fields=dict.fromkeys(fields, DataClass.INTERNAL),
        data_class=DataClass.INTERNAL,
    )


CUSTOMER_CREATED = _event("customer.created", "kind", "lines", "source", "owner_id")
CUSTOMER_CHANGED = _event("customer.changed", "fields", "lines")
CUSTOMER_ASSIGNED = _event("customer.assigned", "owner_id")
CUSTOMER_ARCHIVED = _event("customer.archived")
CONTACT_ADDED = _event("customer.contact.added")
CONTACT_CHANGED = _event("customer.contact.changed", "fields", "ended_consents")
ADDRESS_ADDED = _event("customer.address.added", "kind")
ADDRESS_CHANGED = _event("customer.address.changed", "fields")
ADDRESS_REMOVED = _event("customer.address.removed", "kind")
CUSTOMER_MERGED = _event("customer.merged", "from_id", "lines")
MERGE_UNDONE = _event("customer.merge.undone", "from_id")
# Without the other card: whoever sees this one may have no right to know that it exists.
DUPLICATE_DISMISSED = _event("customer.duplicate.dismissed")
CONSENT_GIVEN = _event("customer.consent.given", "channel", "purpose", "source")
CONSENT_WITHDRAWN = _event("customer.consent.withdrawn", "channel", "purpose")
# Somebody has started to call from the system. It does not say that anybody answered.
CUSTOMER_CALLED = _event("customer.called")

EVENTS = (
    CUSTOMER_CREATED,
    CUSTOMER_CHANGED,
    CUSTOMER_ASSIGNED,
    CUSTOMER_ARCHIVED,
    CONTACT_ADDED,
    CONTACT_CHANGED,
    ADDRESS_ADDED,
    ADDRESS_CHANGED,
    ADDRESS_REMOVED,
    CUSTOMER_MERGED,
    MERGE_UNDONE,
    DUPLICATE_DISMISSED,
    CONSENT_GIVEN,
    CONSENT_WITHDRAWN,
    CUSTOMER_CALLED,
)
