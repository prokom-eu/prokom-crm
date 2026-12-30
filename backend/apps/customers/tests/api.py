"""The panel as the server sees it."""

from typing import Any

from core.auth.models import StaffUser
from core.auth.tests.browser import Browser, logged_in
from core.domain.ids import new_id

CUSTOMERS = "/api/v1/customers"
HOTEL: dict[str, object] = {"kind": "COMPANY", "name": "Hotel Halny", "lines": ["BIZNES"]}


class Panel:
    """Every call is a new click, unless a test gives the key itself."""

    def __init__(self, user: StaffUser) -> None:
        self.browser: Browser = logged_in(user)[0]

    def ask(self, method: str, address: str = "", data: object = None, *, key: str = "") -> Any:
        headers = {
            "X-CSRFToken": self.browser.cookies["csrftoken"].value,
            "Origin": self.browser.origin,
            "Idempotency-Key": key or str(new_id()),
        }
        send = getattr(self.browser, method)
        return send(f"{CUSTOMERS}{address}", data, format="json", headers=headers)

    def read(self, address: str) -> Any:
        return self.browser.get(f"{CUSTOMERS}{address}")
