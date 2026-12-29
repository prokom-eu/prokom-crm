"""Computers and batches for tests. The data is made up."""

from uuid import UUID

from apps.bridge.application.dto import IncomingBatch
from apps.bridge.application.tokens import digest_of
from apps.bridge.domain.batches import IncomingRecord, Value
from apps.bridge.models import BridgeClient
from apps.bridge.permissions import BRIDGE_DELIVER
from core.actions.application.context import Context
from core.auth.tests.builders import CLOCK, NOW
from core.domain.clock import Clock
from core.domain.ids import new_id
from core.events.domain.actor import Actor

TOKEN = "example-token-of-one-computer"
HOTEL: dict[str, Value] = {"name": "Hotel Halny (przykład)", "nip": "1111111111"}


def computer(name: str = "Serwer w biurze", *, token: str | None = TOKEN) -> BridgeClient:
    digest = digest_of(token) if token else None
    return BridgeClient.objects.create(name=name, token_digest=digest, created_at=NOW)


def batch(
    *records: dict[str, Value],
    number: UUID | None = None,
    kind: str = "customers",
    format_version: int = 1,
) -> IncomingBatch:
    listed = [IncomingRecord(str(n), row) for n, row in enumerate(records or (HOTEL,), start=1)]
    return IncomingBatch(number or new_id(), kind, format_version, tuple(listed))


def program(key: str = "k1", *, clock: Clock = CLOCK) -> Context:
    return Context(
        actor=Actor.automated("bridge.batches"),
        granted={BRIDGE_DELIVER},
        clock=clock,
        idempotency_key=key,
    )
