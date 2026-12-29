"""Events never carry a purchase price nor a cost: the log cannot be cleaned."""

from core.dataclass.classes import DataClass
from core.events.registry import EventType


def _event(name: str, *fields: str) -> EventType:
    return EventType(
        name,
        version=1,
        fields=dict.fromkeys(fields, DataClass.INTERNAL),
        data_class=DataClass.INTERNAL,
    )


PRODUCT_ADDED = _event("catalog.product.added")
PRODUCT_CHANGED = _event("catalog.product.changed", "fields")
PRICE_ADDED = _event("catalog.price.added", "source", "valid_from")
SERVICE_ADDED = _event("catalog.service.added")
SERVICE_CHANGED = _event("catalog.service.changed", "fields")
RATE_SET = _event("catalog.rate.set", "net", "valid_from")
BUNDLE_ADDED = _event("catalog.bundle.added")
BUNDLE_CHANGED = _event("catalog.bundle.changed")
CATALOG_IMPORTED = _event("catalog.imported", "added", "skipped", "wrong_eans")

EVENTS = (
    PRODUCT_ADDED,
    PRODUCT_CHANGED,
    PRICE_ADDED,
    SERVICE_ADDED,
    SERVICE_CHANGED,
    RATE_SET,
    BUNDLE_ADDED,
    BUNDLE_CHANGED,
    CATALOG_IMPORTED,
)
