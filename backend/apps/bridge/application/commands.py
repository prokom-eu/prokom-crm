import json
from hashlib import sha256
from uuid import UUID

from apps.bridge.application.dto import BatchLabel, IncomingBatch
from apps.bridge.application.events import (
    BATCH_ACCEPTED,
    BATCH_REFUSED,
    CLIENT_ADDED,
    TOKEN_ISSUED,
    TOKEN_REFUSED,
    TOKEN_WITHDRAWN,
)
from apps.bridge.domain.batches import IncomingRecord
from apps.bridge.models import Batch, BatchState, BridgeClient, StagedRecord, TokenRefusal
from apps.bridge.permissions import BRIDGE_DELIVER, BRIDGE_MANAGE
from core.actions.application.command import command
from core.actions.application.context import Context
from core.domain.errors import DomainError
from core.domain.ids import ObjectRef
from core.locks import lock_name

LONGEST_NAME = 100


class InvalidClientNameError(DomainError, code="invalid_bridge_client_name"):
    pass


class ClientExistsError(DomainError, code="bridge_client_exists"):
    """Two computers under one name; nobody would know whose token to withdraw."""


class UnknownClientError(DomainError, code="unknown_bridge_client"):
    pass


class BatchNumberReusedError(DomainError, code="batch_number_reused"):
    """The number belongs to other data; saving these would hide them or lose the first ones."""


@command(
    name="bridge.add_client",
    description="Dodaje komputer, który będzie wysyłał dane z firmy",
    permission=BRIDGE_MANAGE,
    emits=CLIENT_ADDED.name,
    idempotent=True,
    human_only=True,
)
def add_client(ctx: Context, *, name: str) -> UUID:
    name = name.strip()
    if not 0 < len(name) <= LONGEST_NAME or not name.isprintable():
        raise InvalidClientNameError
    lock_name(f"bridge.client:{name}")
    if BridgeClient.objects.filter(name=name).exists():
        raise ClientExistsError
    client = BridgeClient.objects.create(name=name, created_at=ctx.clock.now())
    ctx.record(CLIENT_ADDED.name, subject=_ref(client), after={"name": name})
    return client.pk


@command(
    name="bridge.issue_token",
    description="Daje komputerowi nowy token; poprzedni przestaje działać",
    permission=BRIDGE_MANAGE,
    emits=TOKEN_ISSUED.name,
    # why: a repeated call only replaces the token again, and its result could not be kept.
    idempotent=False,
    human_only=True,
)
def issue_token(ctx: Context, *, client_id: UUID, token_digest: str) -> None:
    client = _client(client_id)
    client.token_digest, client.token_withdrawn_at = token_digest, None
    client.save(update_fields=["token_digest", "token_withdrawn_at"])
    ctx.record(TOKEN_ISSUED.name, subject=_ref(client))


@command(
    name="bridge.withdraw_token",
    description="Odcina komputer od systemu",
    permission=BRIDGE_MANAGE,
    emits=TOKEN_WITHDRAWN.name,
    idempotent=False,
    human_only=True,
)
def withdraw_token(ctx: Context, *, client_id: UUID) -> None:
    client = _client(client_id)
    client.token_withdrawn_at = ctx.clock.now()
    client.save(update_fields=["token_withdrawn_at"])
    ctx.record(TOKEN_WITHDRAWN.name, subject=_ref(client))


@command(
    name="bridge.accept_batch",
    description="Odkłada paczkę z firmy do poczekalni",
    permission=BRIDGE_DELIVER,
    emits=BATCH_ACCEPTED.name,
    idempotent=True,
    human_only=False,
)
def accept_batch(
    ctx: Context, *, client_id: UUID, batch: IncomingBatch, program_version: str
) -> UUID:
    client = _seen(ctx, client_id, program_version)
    label = batch.label
    accepted = _save_batch(ctx, client, label, size=len(batch.records), problem="")
    StagedRecord.objects.bulk_create(
        StagedRecord(
            batch=accepted,
            kind=label.kind,
            source_id=record.source_id,
            content=dict(record.content),
            content_digest=_digest(record),
        )
        for record in batch.records
    )
    ctx.record(
        BATCH_ACCEPTED.name,
        subject=ObjectRef("bridge_batch", accepted.pk),
        data={"kind": label.kind, "size": len(batch.records)},
    )
    return accepted.pk


@command(
    name="bridge.refuse_batch",
    description="Zapisuje, że paczki z firmy nie da się odczytać",
    permission=BRIDGE_DELIVER,
    emits=BATCH_REFUSED.name,
    idempotent=True,
    human_only=False,
)
def refuse_batch(  # noqa: PLR0913 why: one value more than the shape of a batch, each of them named
    ctx: Context,
    *,
    client_id: UUID,
    label: BatchLabel,
    size: int,
    problem: str,
    program_version: str,
) -> UUID:
    """Without the records: nobody would ever read them here, and the program still has them."""
    client = _seen(ctx, client_id, program_version)
    refused = _save_batch(ctx, client, label, size=size, problem=problem)
    ctx.record(
        BATCH_REFUSED.name,
        subject=ObjectRef("bridge_batch", refused.pk),
        data={
            "kind": label.kind,
            "format_version": label.format_version,
            "size": size,
            "problem": problem,
        },
    )
    return refused.pk


@command(
    name="bridge.note_refused_token",
    description="Zapisuje próbę wejścia ze złym albo wycofanym tokenem",
    permission=BRIDGE_DELIVER,
    emits=TOKEN_REFUSED.name,
    idempotent=False,
    human_only=False,
)
def note_refused_token(ctx: Context, *, client_id: UUID | None) -> None:
    refusal = TokenRefusal.objects.create(client_id=client_id, refused_at=ctx.clock.now())
    ctx.record(
        TOKEN_REFUSED.name,
        subject=ObjectRef("bridge_token_refusal", refusal.pk),
        data={"client_id": str(client_id) if client_id else None},
    )


def _client(client_id: UUID) -> BridgeClient:
    client = BridgeClient.objects.select_for_update().filter(pk=client_id).first()
    if client is None:
        raise UnknownClientError
    return client


def _seen(ctx: Context, client_id: UUID, program_version: str) -> BridgeClient:
    client = _client(client_id)
    if client.token_withdrawn_at is not None:
        # why: withdrawn after this request had shown its token, while it waited for the row.
        raise UnknownClientError
    client.last_seen_at, client.program_version = ctx.clock.now(), program_version
    client.save(update_fields=["last_seen_at", "program_version"])
    return client


def _save_batch(
    ctx: Context, client: BridgeClient, label: BatchLabel, *, size: int, problem: str
) -> Batch:
    """A batch refused by an older version of the server may be accepted by a newer one."""
    now = ctx.clock.now()
    # why: the row of the computer is locked, so nobody saves this batch in the meantime.
    if Batch.objects.filter(client=client, number=label.number, state=BatchState.ACCEPTED).exists():
        raise BatchNumberReusedError
    saved, _ = Batch.objects.update_or_create(
        client=client,
        number=label.number,
        defaults={
            "kind": label.kind,
            "format_version": label.format_version,
            "size": size,
            "content_digest": label.digest,
            "state": BatchState.REFUSED if problem else BatchState.ACCEPTED,
            "problem": problem,
            "read_at": min(label.read_at, now),
            "received_at": now,
        },
    )
    return saved


def _digest(record: IncomingRecord) -> str:
    text = json.dumps(dict(record.content), sort_keys=True, ensure_ascii=False)
    return sha256(text.encode()).hexdigest()


def _ref(client: BridgeClient) -> ObjectRef:
    return ObjectRef("bridge_client", client.pk)
