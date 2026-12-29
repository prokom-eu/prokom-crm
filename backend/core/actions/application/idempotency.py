"""One key, one execution (docs/05 §4)."""

from collections.abc import Mapping
from uuid import UUID

from django.utils.crypto import salted_hmac

from core.actions.application.context import Context
from core.actions.domain.canonical import canonical
from core.actions.models import IdempotencyRecord
from core.domain.errors import DomainError
from core.events.domain.actor import Actor

MAX_KEY_LENGTH = 100


class MissingKeyError(DomainError, code="idempotency_key_missing"):
    """No key, or one that cannot be stored; without it a second click would act again."""


class KeyReusedError(DomainError, code="idempotency_key_reused"):
    """The same key came with other data. The first result would be an answer to something else."""


class ActionInsideItselfError(RuntimeError):
    """An action called itself with its own key, so there is no result to give back yet."""


def claim(
    ctx: Context, action: str, inputs: Mapping[str, object]
) -> tuple[IdempotencyRecord, bool]:
    """The record under this key, and whether this call is the first and has to do the work.

    The claim comes before the work. A parallel call with the same key waits here for the end of
    the first one, and then either gets its result or, if the first one failed, does the work.
    """
    if not 0 < len(ctx.idempotency_key) <= MAX_KEY_LENGTH or not ctx.idempotency_key.isprintable():
        raise MissingKeyError
    mine = IdempotencyRecord(
        actor=_name_of(ctx.actor),
        action=action,
        key=ctx.idempotency_key,
        input_digest=_digest(inputs),
        created_at=ctx.clock.now(),
    )
    IdempotencyRecord.objects.bulk_create([mine], ignore_conflicts=True)
    stored = IdempotencyRecord.objects.get(actor=mine.actor, action=action, key=mine.key)
    is_first = stored.pk == mine.pk
    if stored.input_digest != mine.input_digest:
        raise KeyReusedError
    if not is_first and not stored.finished:
        raise ActionInsideItselfError(action)
    return stored, is_first


def already_done(ctx: Context, action: str) -> bool:
    """For a reaction that works out its inputs from data that may change before it is repeated.

    With other inputs a repeated call is refused, so such a reaction asks first and stops.
    """
    return IdempotencyRecord.objects.filter(
        actor=_name_of(ctx.actor), action=action, key=ctx.idempotency_key, finished=True
    ).exists()


def finish(record: IdempotencyRecord, result_id: UUID | None) -> None:
    record.finished = True
    record.result_id = result_id
    record.save(update_fields=["finished", "result_id"])


def _name_of(actor: Actor) -> str:
    return f"{actor.kind}:{actor.id or actor.automation}:{actor.on_behalf_of or ''}"


def _digest(inputs: Mapping[str, object]) -> str:
    # why: with the secret of the server, because a bare digest of a phone number can be guessed.
    text = canonical(inputs)
    return salted_hmac("core.actions.idempotency", text, algorithm="sha256").hexdigest()
