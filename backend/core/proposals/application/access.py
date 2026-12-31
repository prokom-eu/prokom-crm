"""May this action be proposed to this person at all?"""

from core.actions.application.context import Context
from core.actions.registry import registry
from core.modules.application.queries import is_on
from core.proposals.application.errors import ProposalModuleOffError
from core.proposals.permissions import PROPOSALS_USE
from core.proposals.registry import Proposable, proposables


def require_may_propose(ctx: Context, action: str) -> Proposable:
    """Ask before preparing a proposal, e.g. before paying a model for an answer nobody can use."""
    proposable = proposables.get(action)
    if not is_on(proposable.module, ctx.user):
        raise ProposalModuleOffError
    ctx.require_right(PROPOSALS_USE)
    ctx.require_right(registry.get(action).info.permission)
    return proposable
