from dataclasses import replace

import pytest

from core.modules.registry import (
    Area,
    DuplicateModuleError,
    InvalidModuleError,
    MenuItem,
    ModuleRegistry,
    UnknownModuleError,
)
from core.modules.tests.builders import CUSTOMERS


@pytest.mark.parametrize("code", ["", "Customers", "customers.view", "customers "])
def test_malformed_code_is_refused(code: str) -> None:
    with pytest.raises(InvalidModuleError):
        replace(CUSTOMERS, code=code)


@pytest.mark.parametrize(
    "path", ["", "klienci", "//evil.example", "https://evil.example", "/x?y=1", "/a//b"]
)
def test_menu_leads_only_to_a_screen_of_the_panel(path: str) -> None:
    with pytest.raises(InvalidModuleError):
        MenuItem("Klienci", path, Area.SALES, "customers.view")


def test_module_that_cannot_be_off_has_to_be_on_from_the_start() -> None:
    with pytest.raises(InvalidModuleError):
        replace(CUSTOMERS, on_from_start=False, can_be_off=False)


def test_two_modules_under_one_code_are_refused() -> None:
    registry = ModuleRegistry()
    registry.register(CUSTOMERS)
    registry.register(CUSTOMERS)

    with pytest.raises(DuplicateModuleError):
        registry.register(replace(CUSTOMERS, name="Inni"))


def test_unknown_module_is_an_error_and_not_a_module_that_is_off() -> None:
    with pytest.raises(UnknownModuleError):
        ModuleRegistry().get("customers")
