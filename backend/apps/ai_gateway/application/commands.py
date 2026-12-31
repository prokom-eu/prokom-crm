from decimal import Decimal
from uuid import UUID

import structlog

from apps.ai_gateway.application.budget import require_within_limit
from apps.ai_gateway.application.errors import AiAlreadyAskedError, AiOffError
from apps.ai_gateway.application.events import CALL_FINISHED, CALL_STARTED
from apps.ai_gateway.application.ports import Usage
from apps.ai_gateway.models import AiCall, CallState
from apps.ai_gateway.permissions import AI_USE, MODULE
from core.actions.application.command import command
from core.actions.application.context import Context
from core.actions.application.idempotency import MAX_KEY_LENGTH, MissingKeyError
from core.domain.ids import ObjectRef
from core.modules.application.queries import is_on
from core.permissions.application.records import RecordDeniedError

logger = structlog.get_logger(__name__)


@command(
    name="ai_gateway.begin_call",
    description="Zapisuje pytanie do modelu AI i rezerwuje jego najwyższy koszt",
    permission=AI_USE,
    emits=CALL_STARTED.name,
    # why: a repeated call must not get the first one back, or the model would be asked again.
    # `AiAlreadyAskedError` refuses it instead.
    idempotent=False,
    human_only=False,
)
def begin_call(
    ctx: Context, *, purpose: str, sources: list[str], model: str, worst_cost: Decimal
) -> UUID:
    """Ends before the model is asked, so the cost stays written down whatever happens later."""
    person, now = ctx.require_person(), ctx.clock.now()
    if not 0 < len(ctx.idempotency_key) <= MAX_KEY_LENGTH:
        raise MissingKeyError
    require_within_limit(now, worst_cost)
    # why: after the limit, because it may wait, and AI may be off by then.
    if not is_on(MODULE.code, person):
        raise AiOffError
    if AiCall.objects.filter(asked_by=person, key=ctx.idempotency_key).exists():
        raise AiAlreadyAskedError
    call = AiCall.objects.create(
        asked_by=person,
        key=ctx.idempotency_key,
        purpose=purpose,
        sources=sources,
        model=model,
        cost_usd=worst_cost,
        started_at=now,
    )
    ctx.record(CALL_STARTED.name, subject=_ref(call), data={"purpose": purpose, "model": model})
    return call.pk


@command(
    name="ai_gateway.finish_call",
    description="Dopisuje do pytania zużycie i koszt",
    permission=AI_USE,
    emits=CALL_FINISHED.name,
    idempotent=False,
    human_only=False,
)
def finish_call(ctx: Context, *, call_id: UUID, usage: Usage | None) -> None:
    """Without `usage` there was no answer, and nobody knows whether the provider will charge."""
    started = AiCall.objects.select_for_update().filter(pk=call_id, state=CallState.STARTED)
    call = started.first()
    if call is None:
        raise RecordDeniedError
    ctx.require_object(call)
    call.state = CallState.ANSWERED if usage else CallState.FAILED
    if usage:
        if usage.cost_usd > call.cost_usd:
            # The limit leaks: the adapter promises less than it spends.
            logger.error("ai_cost_over_reservation", model=call.model, call_id=str(call.pk))
        call.tokens_in, call.tokens_out = usage.tokens_in, usage.tokens_out
        call.cost_usd = usage.cost_usd
    call.finished_at = ctx.clock.now()
    call.save()
    ctx.record(
        CALL_FINISHED.name,
        subject=_ref(call),
        data={"state": call.state, "cost_usd": str(call.cost_usd)},
    )


def _ref(call: AiCall) -> ObjectRef:
    return ObjectRef("ai_call", call.pk)
