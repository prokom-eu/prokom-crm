from dataclasses import replace

import pytest

from core.modules.registry import Area, MenuItem, Module, modules
from core.permissions.registry import Permission, registry
from core.permissions.roles import Role

CUSTOMERS = Module(
    "customers",
    "Klienci",
    on_from_start=True,
    menu=(MenuItem("Klienci", "/klienci", Area.SALES, "customers.view"),),
)
TODAY = Module(
    "today",
    "Dziś",
    on_from_start=True,
    menu=(MenuItem("Dziś", "/dzis", Area.TODAY, "today.view"),),
)
TRIAL = replace(CUSTOMERS, code="trial", on_from_start=False, menu=())


@pytest.fixture(autouse=True)
def example_modules(monkeypatch: pytest.MonkeyPatch) -> None:
    """Made-up modules, because the core knows no real one."""
    monkeypatch.setattr(registry, "_permissions", dict(registry._permissions))
    registry.register(Permission("customers.view", "Klienci", {Role.SALES}))
    registry.register(Permission("today.view", "Dziś", {Role.SALES, Role.SHOP}))
    monkeypatch.setattr(modules, "_modules", {})
    # The order of registration differs from the order of the menu on purpose.
    for module in (CUSTOMERS, TODAY, TRIAL):
        modules.register(module)
