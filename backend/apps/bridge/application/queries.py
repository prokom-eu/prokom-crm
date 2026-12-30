from collections import defaultdict
from datetime import datetime
from uuid import UUID

from django.db.models import Max

from apps.bridge.application.dto import ClientState
from apps.bridge.models import Batch, BatchState, BridgeClient


def client_states() -> list[ClientState]:
    """Every computer, and since when we have had no newer data from it (docs/08 §2)."""
    until: defaultdict[UUID, dict[str, datetime]] = defaultdict(dict)
    accepted = Batch.objects.filter(state=BatchState.ACCEPTED).order_by("kind")
    for client_id, kind, last in accepted.values_list("client_id", "kind").annotate(
        last=Max("read_at")
    ):
        until[client_id][kind] = last
    return [
        ClientState(
            id=client.pk,
            name=client.name,
            has_token=client.token_digest is not None and client.token_withdrawn_at is None,
            last_seen_at=client.last_seen_at,
            program_version=client.program_version,
            data_until=until[client.pk],
        )
        for client in BridgeClient.objects.order_by("name")
    ]


def name_of_computer(client_id: UUID | None) -> str:
    computer = BridgeClient.objects.filter(pk=client_id).first() if client_id else None
    # why: a missing name must not stop a warning.
    return computer.name if computer else "nieznany"
