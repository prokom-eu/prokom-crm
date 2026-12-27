import pytest

from core.permissions.registry import Permission, registry
from core.permissions.roles import Role
from core.permissions.switches import SwitchKind


@pytest.fixture(autouse=True)
def example_permissions(monkeypatch: pytest.MonkeyPatch) -> None:
    """Permissions of made-up apps, because the core knows no real one."""
    monkeypatch.setattr(registry, "_permissions", dict(registry._permissions))
    registry.register(Permission("offers.send", "Wysłanie oferty", {Role.SALES}))
    registry.register(
        Permission(
            "offers.view_cost",
            "Ceny zakupu",
            {Role.SALES},
            switch=SwitchKind.PURCHASE_PRICES,
        )
    )
    registry.register(
        Permission("customers.export", "Eksport klientów", set(), switch=SwitchKind.EXPORT)
    )
