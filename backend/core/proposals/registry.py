"""Actions that may be proposed. Every one of them is listed here on purpose (docs/10 §4)."""

from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass

from core.auth.models import StaffUser
from core.domain.errors import DomainError

# Text only: it comes from a model or from a screen, and `read` turns it into proper values.
type Content = Mapping[str, str]
type Inputs = Mapping[str, object]


class InvalidProposalError(DomainError, code="invalid_proposal"):
    """The content does not fit the action. Raise it `from None`: the cause may quote a customer."""


class DuplicateProposableError(ValueError):
    pass


class UnknownProposableError(LookupError):
    """The action does not exist, or nobody has decided that it may be proposed."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Proposable:
    action: str
    # Module that owns the action; turned off, it stops the proposals too.
    module: str
    # Refuses a field it does not know, a missing one and a wrong value.
    read: Callable[[Content], Inputs]
    # What would happen, in words. May show only what this person may see.
    preview: Callable[[StaffUser, Inputs], str]


class ProposableRegistry:
    def __init__(self) -> None:
        self._known: dict[str, Proposable] = {}

    def register(self, proposable: Proposable) -> None:
        # why: Django may start an app twice (tests with other settings); the same entry is fine.
        if self._known.get(proposable.action, proposable) != proposable:
            raise DuplicateProposableError(proposable.action)
        self._known[proposable.action] = proposable

    def get(self, action: str) -> Proposable:
        try:
            return self._known[action]
        except KeyError as error:
            raise UnknownProposableError(action) from error

    def __iter__(self) -> Iterator[Proposable]:
        return iter(self._known.values())


proposables = ProposableRegistry()
