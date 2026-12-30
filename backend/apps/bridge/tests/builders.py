"""Computers and batches for tests. The data is made up."""

from datetime import datetime
from uuid import UUID

from apps.bridge.application.dto import BatchLabel, IncomingBatch, SentBatch
from apps.bridge.application.tokens import digest_of
from apps.bridge.domain.batches import IncomingRecord
from apps.bridge.models import BridgeClient
from apps.bridge.permissions import BRIDGE_DELIVER
from core.actions.application.context import Context
from core.auth.tests.builders import CLOCK, NOW
from core.domain.clock import Clock
from core.domain.ids import new_id

TOKEN = "example-token-of-one-computer"
HOTEL: dict[str, object] = {"name": "Hotel Halny (przykład)", "nip": "1111111111"}


def computer(name: str = "Serwer w biurze", *, token: str | None = TOKEN) -> BridgeClient:
    digest = digest_of(token) if token else None
    return BridgeClient.objects.create(name=name, token_digest=digest, created_at=NOW)


def sent(
    *contents: dict[str, object],
    number: UUID | None = None,
    kind: str = "customers",
    format_version: int = 1,
    read_at: datetime = NOW,
) -> SentBatch:
    return SentBatch(
        number=number or new_id(),
        kind=kind,
        format_version=format_version,
        read_at=read_at,
        rows=[
            {"source_id": str(n), "content": content}
            for n, content in enumerate(contents or (HOTEL,), start=1)
        ],
    )


def batch() -> IncomingBatch:
    """Already read, for a test that calls the action itself."""
    label = BatchLabel(
        number=new_id(), kind="customers", format_version=1, read_at=NOW, digest="ab" * 32
    )
    return IncomingBatch(label, (IncomingRecord("1", HOTEL),))


def program(key: str = "k1", *, clock: Clock = CLOCK) -> Context:
    return Context.for_service(
        "bridge.batches", granted={BRIDGE_DELIVER}, clock=clock, idempotency_key=key
    )
