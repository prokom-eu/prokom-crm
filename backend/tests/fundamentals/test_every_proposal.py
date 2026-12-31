"""Whatever may be proposed is a real action of a real module (docs/05 §9)."""

import pytest

from core.actions.registry import registry as actions
from core.modules.registry import modules
from core.proposals.registry import InvalidProposalError, Proposable, proposables


@pytest.mark.parametrize("proposable", [*proposables], ids=lambda one: one.action)
def test_every_proposal_leads_to_an_action_that_can_be_turned_off(proposable: Proposable) -> None:
    assert actions.get(proposable.action)
    assert modules.get(proposable.module)


@pytest.mark.parametrize("proposable", [*proposables], ids=lambda one: one.action)
def test_every_proposal_refuses_what_it_does_not_know(proposable: Proposable) -> None:
    with pytest.raises(InvalidProposalError):
        proposable.read({"recipient": "ktos@example.test"})


def test_ai_may_propose_exactly_these_actions() -> None:
    """A longer list is a decision: a person accepts quickly what a model has prepared."""
    assert {one.action for one in proposables} == {"cases.create"}
