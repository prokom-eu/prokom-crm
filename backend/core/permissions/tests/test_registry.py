import pytest

from core.permissions.registry import (
    DuplicatePermissionError,
    InvalidPermissionError,
    Permission,
    UnknownPermissionError,
    registry,
)
from core.permissions.switches import SwitchKind


@pytest.mark.parametrize("code", ["offers", "offers.", "Offers.send", "offers.send.now", ""])
def test_code_names_an_app_and_an_action(code: str) -> None:
    with pytest.raises(InvalidPermissionError):
        Permission(code, "Opis", set())


def test_switch_of_one_line_cannot_decide_about_a_permission() -> None:
    """The permission would not know which line to ask about."""
    with pytest.raises(InvalidPermissionError):
        Permission("offers.approve", "Opis", set(), switch=SwitchKind.LINE)


def test_two_apps_cannot_register_the_same_code() -> None:
    """The second one could quietly widen the first."""
    with pytest.raises(DuplicatePermissionError):
        registry.register(Permission("offers.send", "Inny opis", set()))


def test_app_started_twice_registers_the_same_permission_again() -> None:
    registry.register(registry.get("offers.send"))


def test_registry_tells_which_codes_it_knows() -> None:
    assert "offers.send" in registry
    assert "offers.sned" not in registry


def test_unknown_code_is_an_error() -> None:
    with pytest.raises(UnknownPermissionError):
        registry.get("offers.sned")
