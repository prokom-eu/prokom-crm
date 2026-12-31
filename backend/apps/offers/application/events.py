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


OFFER_CREATED = _event("offer.created", "kind", "line", "number")
VERSION_CHANGED = _event("offer.version.changed", "version")

EVENTS = (OFFER_CREATED, VERSION_CHANGED)
