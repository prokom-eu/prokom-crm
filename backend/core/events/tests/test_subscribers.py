import pytest

from core.events.subscribers import (
    DuplicateSubscriberError,
    InvalidSubscriberError,
    Subscriber,
    SubscriberRegistry,
    UnknownSubscriberError,
)


def nothing(*_: object) -> None:
    pass


def test_subscriber_gets_only_the_events_it_asked_for() -> None:
    registry = SubscriberRegistry()
    wanted = Subscriber("cases.follow", {"offer.sent"}, nothing)
    registry.register(wanted)
    registry.register(Subscriber("cases.other", {"offer.lost"}, nothing))

    assert registry.of("offer.sent") == [wanted]


def test_name_is_taken_only_once() -> None:
    registry = SubscriberRegistry()
    registry.register(Subscriber("cases.follow", {"offer.sent"}, nothing))

    with pytest.raises(DuplicateSubscriberError):
        registry.register(Subscriber("cases.follow", {"offer.lost"}, nothing))


def test_unknown_subscriber_is_an_error() -> None:
    with pytest.raises(UnknownSubscriberError):
        SubscriberRegistry().get("cases.follow")


@pytest.mark.parametrize(
    ("name", "events"),
    [
        ("follow", {"offer.sent"}),
        ("cases.follow", set()),
        ("cases." + "a" * 55, {"offer.sent"}),
    ],
)
def test_incomplete_subscriber_is_refused(name: str, events: set[str]) -> None:
    with pytest.raises(InvalidSubscriberError):
        Subscriber(name, events, nothing)
