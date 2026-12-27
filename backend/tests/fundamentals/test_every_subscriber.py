"""A subscriber of a mistyped event would wait for ever and nobody would notice."""

import pytest

from core.events.registry import EventTypeRegistry, UnknownEventTypeError, event_types
from core.events.subscribers import Subscriber, SubscriberRegistry, subscribers


def require_known_events(registry: SubscriberRegistry, known: EventTypeRegistry) -> None:
    for subscriber in registry:
        for name in subscriber.events:
            known.get(name)


def test_every_subscriber_waits_for_events_that_exist() -> None:
    require_known_events(subscribers, event_types)


def test_mistyped_event_is_noticed() -> None:
    registry = SubscriberRegistry()
    registry.register(Subscriber("example.follow", {"example.typo"}, lambda *_: None))

    with pytest.raises(UnknownEventTypeError):
        require_known_events(registry, EventTypeRegistry())
