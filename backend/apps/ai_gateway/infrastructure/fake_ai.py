"""A model that sends nothing anywhere: for tests and for work on a computer (docs/10 §3)."""

from collections.abc import Mapping
from decimal import Decimal
from typing import ClassVar

from apps.ai_gateway.application.ports import AiUnavailableError, Prompt, Reply, Usage


class FakeAi:
    """Says what somebody has prepared for this text. Shared, as every question makes its own."""

    name: ClassVar[str] = "fake"
    answers: ClassVar[dict[str, Mapping[str, object]]] = {}
    sent: ClassVar[list[Prompt]] = []
    worst: ClassVar[Decimal] = Decimal(0)
    usage: ClassVar[Usage] = Usage(0, 0, Decimal(0))

    def worst_cost(self, prompt: Prompt) -> Decimal:  # noqa: ARG002 why: the port needs it
        return self.worst

    def answer(self, prompt: Prompt) -> Reply:
        self.sent.append(prompt)
        prepared = self.answers.get(" ".join(prompt.quotes))
        if prepared is None:
            raise AiUnavailableError
        return Reply(prepared, self.usage)
