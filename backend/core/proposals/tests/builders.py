"""A proposal of an action that the core has itself, so these tests need no app."""

from collections.abc import Mapping
from uuid import UUID

import pytest

from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK
from core.domain.ids import ObjectRef, new_id
from core.modules.registry import Module, modules
from core.proposals.application.commands import make_proposal
from core.proposals.models import Proposal
from core.proposals.registry import InvalidProposalError, Proposable, proposables

BASIS = ObjectRef("example_call", UUID("01942f00-0000-7000-8000-000000000001"))
CONTENT = {"screen": "/klienci", "text": "Za małe litery"}


def _read(content: Mapping[str, str]) -> dict[str, object]:
    if content.keys() != CONTENT.keys():
        raise InvalidProposalError
    return dict(content)


def _preview(_user: StaffUser, inputs: Mapping[str, object]) -> str:
    return f"Uwaga: {inputs['text']}"


EXAMPLE = Module("example", "Przykład", on_from_start=True)
FEEDBACK = Proposable(action="feedback.send", module=EXAMPLE.code, read=_read, preview=_preview)


def register_proposable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(proposables, "_known", dict(proposables._known))
    proposables.register(FEEDBACK)
    monkeypatch.setattr(modules, "_modules", dict(modules._modules))
    modules.register(EXAMPLE)


def as_(user: StaffUser, key: str = "") -> Context:
    return Context.for_person(user, clock=CLOCK, idempotency_key=key or str(new_id()))


def proposal_for(user: StaffUser) -> Proposal:
    made: UUID = make_proposal(
        as_(user),
        action=FEEDBACK.action,
        content=CONTENT,
        author="example.reader",
        basis=BASIS,
    )
    return Proposal.objects.get(pk=made)
