import re
from uuid import UUID

from core.actions.application.command import command
from core.actions.application.context import Context
from core.actions.registry import registry
from core.domain.ids import ObjectRef
from core.permissions.application.records import RecordDeniedError
from core.proposals.application.access import require_may_propose
from core.proposals.application.errors import ProposalDecidedError
from core.proposals.application.events import (
    PROPOSAL_ACCEPTED,
    PROPOSAL_MADE,
    PROPOSAL_REJECTED,
)
from core.proposals.models import Decision, Proposal
from core.proposals.permissions import PROPOSALS_USE

# why: it goes to the log, which cannot be cleaned, so it is a code and never a text.
_AUTHOR = re.compile(r"[a-z][a-z_]*\.[a-z][a-z_]*")


class InvalidAuthorError(ValueError):
    pass


@command(
    name="proposals.make",
    description="Zapisuje propozycję czynności do decyzji człowieka",
    permission=PROPOSALS_USE,
    emits=PROPOSAL_MADE.name,
    idempotent=True,
    human_only=False,
)
def make_proposal(
    ctx: Context, *, action: str, content: dict[str, str], author: str, basis: ObjectRef
) -> UUID:
    if not _AUTHOR.fullmatch(author):
        raise InvalidAuthorError
    person = ctx.require_person()
    proposable = require_may_propose(ctx, action)
    made = Proposal.objects.create(
        action=action,
        author=author,
        made_for=person,
        basis_kind=basis.kind,
        basis_id=basis.id,
        content=content,
        preview=proposable.preview(person, proposable.read(content)),
        made_at=ctx.clock.now(),
    )
    ctx.record(PROPOSAL_MADE.name, subject=_ref(made), data={"action": action, "author": author})
    return made.pk


@command(
    name="proposals.accept",
    description="Przyjmuje propozycję, także z poprawkami, i wykonuje jej czynność",
    permission=PROPOSALS_USE,
    emits=PROPOSAL_ACCEPTED.name,
    idempotent=True,
    human_only=True,
)
def accept_proposal(ctx: Context, *, proposal_id: UUID, corrections: dict[str, str]) -> UUID:
    """Returns the record made by the action, which runs as if the person had used its screen."""
    proposal = _undecided(ctx, proposal_id)
    proposable = require_may_propose(ctx, proposal.action)
    changed = {
        name: value for name, value in corrections.items() if proposal.content.get(name) != value
    }
    inputs = proposable.read({**proposal.content, **changed})
    result: UUID = registry.get(proposal.action)(ctx, **inputs)
    proposal.corrections, proposal.result_id = changed, result
    _decide(ctx, proposal, Decision.ACCEPTED)
    ctx.record(
        PROPOSAL_ACCEPTED.name,
        subject=_ref(proposal),
        data={"action": proposal.action, "corrected": sorted(changed), "result_id": str(result)},
    )
    return result


@command(
    name="proposals.reject",
    description="Odrzuca propozycję; nic się nie wykonuje",
    permission=PROPOSALS_USE,
    emits=PROPOSAL_REJECTED.name,
    idempotent=False,
    human_only=True,
)
def reject_proposal(ctx: Context, *, proposal_id: UUID) -> None:
    proposal = _undecided(ctx, proposal_id)
    _decide(ctx, proposal, Decision.REJECTED)
    ctx.record(PROPOSAL_REJECTED.name, subject=_ref(proposal), data={"action": proposal.action})


def _undecided(ctx: Context, proposal_id: UUID) -> Proposal:
    """Nobody else decides about it until the end of the action."""
    proposal = Proposal.objects.select_for_update(no_key=True).filter(pk=proposal_id).first()
    if proposal is None:
        raise RecordDeniedError
    ctx.require_object(proposal)
    if proposal.decision:
        raise ProposalDecidedError
    return proposal


def _decide(ctx: Context, proposal: Proposal, decision: Decision) -> None:
    proposal.decision, proposal.decided_by = decision, ctx.require_person()
    proposal.decided_at = ctx.clock.now()
    # why: what was proposed stays as it was, so these are the only columns that change.
    proposal.save(
        update_fields=["decision", "decided_by", "decided_at", "corrections", "result_id"]
    )


def _ref(proposal: Proposal) -> ObjectRef:
    return ObjectRef("proposal", proposal.pk)
