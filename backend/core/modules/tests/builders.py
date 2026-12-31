"""Made-up modules, because the core knows no real one."""

from dataclasses import replace

import pytest

from core.auth.models import StaffUser
from core.auth.tests.builders import NOW, staff
from core.modules.models import ModuleSwitch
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
    "diary",
    "Dziś",
    on_from_start=True,
    menu=(MenuItem("Dziś", "/dzis", Area.TODAY, "diary.view"),),
)
TRIAL = replace(CUSTOMERS, code="trial", on_from_start=False, menu=())


MADE_UP = {"customers.view", "diary.view"}


def register_examples(monkeypatch: pytest.MonkeyPatch) -> None:
    # why: an app may have the same names by now, with other definitions.
    real = {code: one for code, one in registry._permissions.items() if code not in MADE_UP}
    monkeypatch.setattr(registry, "_permissions", real)
    registry.register(Permission("customers.view", "Klienci", {Role.SALES}))
    registry.register(Permission("diary.view", "Dziś", {Role.SALES, Role.SHOP}))
    monkeypatch.setattr(modules, "_modules", {})
    # The order of registration differs from the order of the menu on purpose.
    for module in (CUSTOMERS, TODAY, TRIAL):
        modules.register(module)


def turn(module: str, *, on: bool, user: StaffUser | None = None) -> None:
    boss = StaffUser.objects.order_by("id").first() or staff("szef@example.test")
    ModuleSwitch.objects.create(
        module=module, user=user, enabled=on, changed_by=boss, changed_at=NOW
    )
