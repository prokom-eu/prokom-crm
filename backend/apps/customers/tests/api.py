"""The panel as the server sees it."""

from core.auth.models import StaffUser
from core.auth.tests.panel import Panel as AnyPanel

HOTEL: dict[str, object] = {"kind": "COMPANY", "name": "Hotel Halny", "lines": ["BIZNES"]}


class Panel(AnyPanel):
    def __init__(self, user: StaffUser) -> None:
        super().__init__(user, "/api/v1/customers")
