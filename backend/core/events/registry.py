"""Definitions of events. Every app registers its own when it starts (docs/05 §3)."""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from core.dataclass.classes import DataClass, highest

_NAME = re.compile(r"[a-z][a-z_]*(\.[a-z][a-z_]*){1,2}")


class InvalidEventTypeError(ValueError):
    pass


class DuplicateEventTypeError(ValueError):
    pass


class UnknownEventTypeError(LookupError):
    """A mistyped name. Nobody would ever receive such an event."""


@dataclass(frozen=True, slots=True)
class EventType:
    """What an event is called and what it may carry. Other fields need a new version."""

    name: str
    version: int
    fields: Mapping[str, DataClass]
    # Of the fact alone: who did it and when. The content can only make an event more secret.
    data_class: DataClass = DataClass.INTERNAL

    def __post_init__(self) -> None:
        if not _NAME.fullmatch(self.name) or self.version < 1:
            raise InvalidEventTypeError(self.name, self.version)

    def class_with(self, carried: Iterable[str]) -> DataClass:
        """How secret an event is when it carries these fields."""
        return highest([self.data_class, *(self.fields[name] for name in carried)])


class EventTypeRegistry:
    def __init__(self) -> None:
        self._types: dict[str, EventType] = {}

    def register(self, event_type: EventType) -> None:
        # why: Django may start an app twice (tests with other settings); the same entry is fine.
        if self._types.get(event_type.name, event_type) != event_type:
            raise DuplicateEventTypeError(event_type.name)
        self._types[event_type.name] = event_type

    def get(self, name: str) -> EventType:
        try:
            return self._types[name]
        except KeyError as error:
            raise UnknownEventTypeError(name) from error


event_types = EventTypeRegistry()
