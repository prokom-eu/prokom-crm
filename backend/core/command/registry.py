"""Commands that the bar understands. Each app registers its own; the core knows none by name."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

from django.db.models import Model, QuerySet

from core.command.domain.sentence import Named, Verb


class DuplicateCommandError(ValueError):
    pass


@dataclass(frozen=True, slots=True, kw_only=True)
class BarCommand:
    """Words that start it and the right of the action that the screen will call."""

    verb: Verb
    module: str
    permission: str
    # Whoever has this right may be the somebody of the sentence.
    somebody_with: str = ""


@dataclass(frozen=True, slots=True, kw_only=True)
class CustomerNames:
    """Rights are not its business: the core narrows the answer down afterwards."""

    model: type[Model]
    module: str
    view: str
    # By patterns of how words begin, because the rest changes with the grammatical case.
    # The best first; `points` says how many of the patterns fit.
    find: Callable[[tuple[str, ...]], QuerySet[Any]]
    named: Callable[[Any], Named]


type NumberReader = Callable[[str], tuple[str, str] | None]


class BarCommands:
    def __init__(self) -> None:
        self._commands: dict[str, BarCommand] = {}
        self.customers: CustomerNames | None = None
        self.number_of: NumberReader = lambda _text: None

    def register(self, command: BarCommand) -> None:
        # why: Django may start an app twice (tests with other settings); the same entry is fine.
        if self._commands.get(command.verb.kind, command) != command:
            raise DuplicateCommandError(command.verb.kind)
        self._commands[command.verb.kind] = command

    def of_kind(self, kind: str) -> BarCommand:
        return self._commands[kind]

    def __iter__(self) -> Iterator[BarCommand]:
        return iter(self._commands.values())


bar_commands = BarCommands()
