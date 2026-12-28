import pytest

from core.dataclass.classes import DataClass
from core.events.registry import (
    DuplicateEventTypeError,
    EventType,
    EventTypeRegistry,
    InvalidEventTypeError,
    UnknownEventTypeError,
)

SENT = EventType(
    "offer.version.sent",
    version=1,
    fields={"channel": DataClass.INTERNAL},
    data_class=DataClass.INTERNAL,
)


@pytest.mark.parametrize(
    ("name", "version"),
    [("sent", 1), ("Offer.sent", 1), ("offer.sent ", 1), ("a.b.c.d", 1), ("offer.sent", 0)],
)
def test_malformed_definition_is_refused(name: str, version: int) -> None:
    with pytest.raises(InvalidEventTypeError):
        EventType(name, version=version, fields={}, data_class=DataClass.INTERNAL)


def test_two_meanings_of_one_name_are_refused() -> None:
    registry = EventTypeRegistry()
    registry.register(SENT)
    registry.register(SENT)

    with pytest.raises(DuplicateEventTypeError):
        registry.register(EventType(SENT.name, version=2, fields={}, data_class=DataClass.INTERNAL))


def test_unknown_name_is_an_error() -> None:
    with pytest.raises(UnknownEventTypeError):
        EventTypeRegistry().get("offer.version.sent")
