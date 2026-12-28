"""Every app is a module that can be turned off, and its menu names rights that exist."""

from collections.abc import Iterable

import pytest
from django.apps import apps

from core.modules.registry import Area, MenuItem, Module, ModuleRegistry, modules
from core.permissions.registry import UnknownPermissionError
from core.permissions.registry import registry as permissions


def without_a_module(installed: Iterable[str], registry: ModuleRegistry) -> set[str]:
    codes = {name.removeprefix("apps.") for name in installed if name.startswith("apps.")}
    return codes - {module.code for module in registry}


def require_known_rights(registry: ModuleRegistry) -> None:
    for module in registry:
        for item in module.menu:
            permissions.get(item.permission)


def test_every_app_can_be_turned_off() -> None:
    assert without_a_module([app.name for app in apps.get_app_configs()], modules) == set()


def test_app_without_a_switch_is_noticed() -> None:
    assert without_a_module(["core.auth", "apps.offers"], ModuleRegistry()) == {"offers"}


def test_every_item_of_the_menu_names_a_known_right() -> None:
    require_known_rights(modules)


def test_mistyped_right_in_the_menu_is_noticed() -> None:
    registry = ModuleRegistry()
    item = MenuItem("Oferty", "/oferty", Area.SALES, "offers.veiw")
    registry.register(Module("offers", "Oferty", on_from_start=True, menu=(item,)))

    with pytest.raises(UnknownPermissionError):
        require_known_rights(registry)
