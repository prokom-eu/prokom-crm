"""The panel as the server sees it."""

from typing import Any
from uuid import UUID

from core.auth.models import StaffUser
from core.auth.tests.panel import Panel as AnyPanel


class Panel(AnyPanel):
    def __init__(self, user: StaffUser) -> None:
        super().__init__(user, "/api/v1/offers")


def line(**fields: Any) -> dict[str, Any]:
    """A line that somebody has written by hand."""
    return {
        "kind": "PRODUCT",
        "name": "Kamera ćwiczebna",
        "description": "",
        "unit": "szt.",
        "vat_rate": "23",
        "quantity": "1.000",
        "unit_price": "100.00",
        "entered_as": "NET",
        "discount_percent": "0.00",
        **fields,
    }


def content(issuer_id: UUID, *lines: dict[str, Any], **fields: Any) -> dict[str, Any]:
    """One set with these lines."""
    return {
        "layout": "SET",
        "basis": "NET",
        "issuer_id": str(issuer_id),
        "valid_until": "2027-01-28",
        "blocks": ["TERMS", "CONTACT"],
        "intro": "",
        "terms": "Termin 7 dni",
        "cheaper_way": "",
        "variants": [{"name": "", "lines": list(lines)}],
        **fields,
    }
