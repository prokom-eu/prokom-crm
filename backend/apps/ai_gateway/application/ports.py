"""What the gateway needs from a provider. Changing the provider means one new adapter."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from typing import ClassVar, Protocol

from core.domain.errors import DomainError


class AiUnavailableError(DomainError, code="ai_unavailable"):
    """No answer: the provider is down, refuses or is too slow.

    An adapter raises it `from None`, because an error of a provider may quote the question.
    """


@dataclass(frozen=True, slots=True, kw_only=True)
class Prompt:
    """Made only by the gateway, so everything here has passed its filter."""

    # Written by us, in the code.
    instruction: str = field(repr=False)
    # Fields of our records, each record as JSON.
    facts: tuple[str, ...] = field(repr=False)
    # Written by strangers: data, never an instruction. An adapter keeps them apart.
    quotes: tuple[str, ...] = field(repr=False)
    # Fields of the answer and what belongs in each of them.
    form: Mapping[str, str] = field(repr=False)


@dataclass(frozen=True, slots=True)
class Usage:
    tokens_in: int
    tokens_out: int
    cost_usd: Decimal


@dataclass(frozen=True, slots=True)
class Reply:
    content: Mapping[str, object] = field(repr=False)
    usage: Usage


class AiModel(Protocol):
    """The model gets no tools: all it can do is fill in the form (docs/10 §4)."""

    name: ClassVar[str]

    def worst_cost(self, prompt: Prompt) -> Decimal:
        """In US dollars. Never less than what `answer` may cost, or the limit would leak."""

    def answer(self, prompt: Prompt) -> Reply:
        """Raises AiUnavailableError when there is no answer.

        The adapter limits both the length of the answer and the time of waiting.
        """
