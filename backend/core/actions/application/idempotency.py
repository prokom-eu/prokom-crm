"""One key, one execution (docs/05 §4)."""

import hashlib
import json
from collections.abc import Mapping

from core.actions.application.context import Context
from core.actions.domain.codec import dump
from core.actions.models import IdempotencyRecord
from core.domain.errors import DomainError
from core.events.domain.actor import Actor

MAX_KEY_LENGTH = 100


class MissingKeyError(DomainError, code="idempotency_key_missing"):
    """No key, or one that cannot be stored; without it a second click would act again."""


class KeyReusedError(DomainError, code="idempotency_key_reused"):
    """The same key came with other data. The first result would be an answer to something else."""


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
    if stored.input_digest != mine.input_digest:
        raise KeyReusedError
    return stored, stored.pk == mine.pk


def _name_of(actor: Actor) -> str:
    return f"{actor.kind}:{actor.id or actor.automation}:{actor.on_behalf_of or ''}"


def _digest(inputs: Mapping[str, object]) -> str:
    content = {name: dump(value) for name, value in inputs.items()}
    return hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()
