"""What happens when the program in the company knocks."""

import json
from datetime import timedelta
from hashlib import sha256
from uuid import UUID

from django.db import transaction

from apps.bridge.application.commands import (
    BatchNumberReusedError,
    accept_batch,
    note_refused_token,
    refuse_batch,
)
from apps.bridge.application.dto import BatchLabel, IncomingBatch, SentBatch
from apps.bridge.application.tokens import digest_of
from apps.bridge.domain.batches import InvalidBatchError, UnknownBatchFormatError, read_records
from apps.bridge.models import Batch, BatchState, BridgeClient, TokenRefusal
from core.actions.application.context import Context
from core.locks import lock_name

# why: the log can never be cleaned, and anybody can send wrong tokens as fast as they like.
ONE_NOTE_IN = timedelta(minutes=10)


def client_with(token: str) -> tuple[UUID | None, bool]:
    """Whose token it is and whether it still lets in."""
    client = BridgeClient.objects.filter(token_digest=digest_of(token)).first()
    if client is None:
        return None, False
    return client.pk, client.token_withdrawn_at is None


def note_refusal(ctx: Context, *, client_id: UUID | None) -> None:
    lately = TokenRefusal.objects.filter(
        client_id=client_id, refused_at__gt=ctx.clock.now() - ONE_NOTE_IN
    )
    if lately.exists():
        return
    with transaction.atomic():
        # why: a flood comes in many requests at once, and each of them would see no note yet.
        lock_name(f"bridge.refusal:{client_id}")
        if not lately.all().exists():
            note_refused_token(ctx, client_id=client_id)


def receive(ctx: Context, *, client_id: UUID, sent: SentBatch, program_version: str) -> None:
    """Accepts the batch, or remembers why it could not and says so.

    The program repeats a batch whose answer got lost. By then the server may know other formats
    and the program may be newer, so a batch that we already have is recognised by its content.
    """
    label = _label_of(sent)
    known = Batch.objects.filter(client=client_id, number=label.number).first()
    if known and known.content_digest != label.digest:
        raise BatchNumberReusedError
    if known and known.state == BatchState.ACCEPTED:
        return
    try:
        records = read_records(label.kind, label.format_version, sent.rows)
        accept_batch(
            ctx,
            client_id=client_id,
            batch=IncomingBatch(label, records),
            program_version=program_version,
        )
    except (UnknownBatchFormatError, InvalidBatchError) as error:
        if not known or known.problem != error.code:
            refuse_batch(
                ctx,
                client_id=client_id,
                label=label,
                size=len(sent.rows),
                problem=error.code,
                program_version=program_version,
            )
        raise


def _label_of(sent: SentBatch) -> BatchLabel:
    whole = [sent.kind, sent.format_version, sent.read_at.isoformat(), sent.rows]
    text = json.dumps(whole, sort_keys=True)
    return BatchLabel(
        number=sent.number,
        kind=sent.kind,
        format_version=sent.format_version,
        read_at=sent.read_at,
        digest=sha256(text.encode()).hexdigest(),
    )
