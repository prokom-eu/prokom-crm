"""All actions of the system: for tests, the AI gateway and documentation (docs/05 §4)."""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, Protocol

_NAME = re.compile(r"[a-z][a-z_]*\.[a-z][a-z_]*")


class InvalidActionError(ValueError):
    pass


class DuplicateActionError(ValueError):
    pass


class UnknownActionError(LookupError):
    pass


@dataclass(frozen=True, slots=True, kw_only=True)
class ActionInfo:
    name: str
    description: str
    permission: str
    # The event that must be recorded; the action may record no other.
    emits: str
    # Creates a record or sends something: a repeated call must not do it again.
    idempotent: bool
    # Sends something to a customer, changes a price, gives a discount or removes data.
    human_only: bool

    def __post_init__(self) -> None:
        if not _NAME.fullmatch(self.name) or not self.description or not self.emits:
            raise InvalidActionError(self.name)


class Action(Protocol):
    info: ActionInfo

    def __call__(self, *args: Any, **inputs: Any) -> Any: ...


class ActionRegistry:
    def __init__(self) -> None:
        self._actions: dict[str, Action] = {}

    def register(self, action: Action) -> None:
        if action.info.name in self._actions:
            raise DuplicateActionError(action.info.name)
        self._actions[action.info.name] = action

    def get(self, name: str) -> Action:
        try:
            return self._actions[name]
        except KeyError as error:
            raise UnknownActionError(name) from error

    def __iter__(self) -> Iterator[Action]:
        return iter(self._actions.values())


registry = ActionRegistry()
