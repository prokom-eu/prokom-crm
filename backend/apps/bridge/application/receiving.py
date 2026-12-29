"""What happens when the program in the company knocks."""

from datetime import timedelta
from uuid import UUID

from apps.bridge.application.commands import accept_batch, note_refused_token, refuse_batch
from apps.bridge.application.dto import IncomingBatch
from apps.bridge.application.tokens import digest_of
from apps.bridge.domain.batches import InvalidBatchError, UnknownBatchFormatError, require_readable
from apps.bridge.models import BridgeClient, TokenRefusal
from core.actions.application.context import Context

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
    if not lately.exists():
        note_refused_token(ctx, client_id=client_id)


def receive(ctx: Context, *, client_id: UUID, batch: IncomingBatch, program_version: str) -> None:
    """Accepts the batch, or remembers why it could not and says so."""
    try:
        # why: before the action, whose key cannot be compared for a value that we do not know.
        require_readable(batch.label.kind, batch.label.format_version, batch.records)
        accept_batch(ctx, client_id=client_id, batch=batch, program_version=program_version)
    except (UnknownBatchFormatError, InvalidBatchError) as error:
        refuse_batch(
            ctx,
            client_id=client_id,
            label=batch.label,
            size=len(batch.records),
            problem=error.code,
            program_version=program_version,
        )
        raise
