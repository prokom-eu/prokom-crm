"""Who reacts to which events. An app declares its reactions in `application/reactions.py`."""

import re
from collections.abc import Callable, Iterator, Set
from dataclasses import dataclass

from core.domain.clock import Clock
from core.events.domain.recorded import RecordedEvent

_NAME = re.compile(r"[a-z][a-z_]*\.[a-z][a-z_]*")
_LONGEST_NAME = 60

type Reaction = Callable[[RecordedEvent, Clock], None]


class InvalidSubscriberError(ValueError):
    pass


class DuplicateSubscriberError(ValueError):
    pass


class UnknownSubscriberError(LookupError):
    """A delivery waits for code that is not here, e.g. during an update of the server."""


@dataclass(frozen=True, slots=True)
class Subscriber:
    # Stored with every waiting delivery, so a new name means a new subscriber.
    name: str
    events: Set[str]
    react: Reaction

    def __post_init__(self) -> None:
        # why: the length too, or saving an event of another app would fail.
        is_named = _NAME.fullmatch(self.name) and len(self.name) <= _LONGEST_NAME
        if not is_named or not self.events:
            raise InvalidSubscriberError(self.name)


class SubscriberRegistry:
    def __init__(self) -> None:
        self._subscribers: dict[str, Subscriber] = {}

    def register(self, subscriber: Subscriber) -> None:
        if subscriber.name in self._subscribers:
            raise DuplicateSubscriberError(subscriber.name)
        self._subscribers[subscriber.name] = subscriber

    def get(self, name: str) -> Subscriber:
        try:
            return self._subscribers[name]
        except KeyError as error:
            raise UnknownSubscriberError(name) from error

    def of(self, event_type: str) -> list[Subscriber]:
        return [one for one in self if event_type in one.events]

    def __iter__(self) -> Iterator[Subscriber]:
        return iter(self._subscribers.values())


subscribers = SubscriberRegistry()


def subscriber(name: str, *, events: Set[str]) -> Callable[[Reaction], Reaction]:
    """A reaction runs at least once and in no fixed order, so it has to bear a repetition.

    Only what it saves in the database is safe. Work left for `on_commit` runs after the delivery
    is over and is not repeated, so it needs a state of its own (docs/03 §5).
    """

    def declare(react: Reaction) -> Reaction:
        subscribers.register(Subscriber(name, events, react))
        return react

    return declare
