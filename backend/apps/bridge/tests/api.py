"""The program as the server sees it."""

from typing import Any

from rest_framework.test import APIClient

from apps.bridge.tests.builders import HOTEL, TOKEN
from core.auth.tests.builders import NOW
from core.domain.ids import new_id

BATCHES = "/api/bridge/v1/batches"


def letter(**changes: object) -> dict[str, object]:
    return {
        "id": str(new_id()),
        "kind": "customers",
        "format_version": 1,
        "read_at": NOW.isoformat(),
        "records": [{"source_id": "1", "content": HOTEL}],
        **changes,
    }


def send(body: object, *, token: str = TOKEN, header: str | None = None) -> Any:
    headers = {
        "Authorization": f"Bearer {token}" if header is None else header,
        "User-Agent": "prokom-agent/0.1.0",
    }
    return APIClient().post(BATCHES, body, format="json", headers=headers)
