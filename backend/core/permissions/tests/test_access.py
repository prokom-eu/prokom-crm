import pytest

from core.auth.models import SecurityEvent, StaffUser
from core.auth.tests.builders import CLOCK, NOW, staff
from core.permissions.application.access import (
    AccessDeniedError,
    has_permission,
    permissions_of,
    require_permission,
    switched_on,
)
from core.permissions.application.switches import change_access
from core.permissions.models import AccessSwitch
from core.permissions.registry import UnknownPermissionError, registry
from core.permissions.roles import Role
from core.permissions.switches import InvalidSwitchTargetError, Switch, SwitchKind

pytestmark = pytest.mark.django_db


@pytest.fixture
def owner() -> StaffUser:
    return staff("szef@example.test", role=Role.OWNER)


def person(role: Role) -> StaffUser:
    return staff("anna@example.test", role=role)


@pytest.mark.parametrize(
    ("role", "allowed"),
    [
        (Role.OWNER, {"access.manage", "offers.send", "offers.view_cost", "customers.export"}),
        (Role.SALES, {"offers.send", "offers.view_cost"}),
        (Role.SHOP, set()),
        (Role.TIME_ONLY, set()),
    ],
)
def test_role_gives_exactly_these_permissions(role: Role, allowed: set[str]) -> None:
    user = person(role)

    assert permissions_of(user) == allowed
    assert {p.code for p in registry if has_permission(user, p.code)} == allowed


def test_switch_gives_a_permission_the_role_does_not(owner: StaffUser) -> None:
    seller = person(Role.SHOP)

    change_access(
        seller, Switch(SwitchKind.PURCHASE_PRICES), enabled=True, actor=owner, clock=CLOCK
    )

    assert permissions_of(seller) == {"offers.view_cost"}
    assert has_permission(seller, "offers.view_cost")


def test_switch_takes_away_a_permission_of_the_role(owner: StaffUser) -> None:
    salesperson = person(Role.SALES)

    change_access(
        salesperson, Switch(SwitchKind.PURCHASE_PRICES), enabled=False, actor=owner, clock=CLOCK
    )

    assert permissions_of(salesperson) == {"offers.send"}
    assert not has_permission(salesperson, "offers.view_cost")


def test_switch_of_one_person_does_not_help_another(owner: StaffUser) -> None:
    seller = person(Role.SHOP)
    other = staff("piotr@example.test", role=Role.SHOP)

    change_access(seller, Switch(SwitchKind.EXPORT), enabled=True, actor=owner, clock=CLOCK)

    assert not has_permission(other, "customers.export")


@pytest.mark.parametrize("role", list(Role))
def test_disabled_account_has_no_permissions(role: Role) -> None:
    user = staff(role=role, is_active=False)

    assert permissions_of(user) == frozenset()
    assert not has_permission(user, "offers.send")


def test_missing_permission_is_refused_with_its_name() -> None:
    with pytest.raises(AccessDeniedError) as caught:
        require_permission(person(Role.SHOP), "offers.send")

    assert caught.value.details == {"permission": "offers.send"}


def test_mistyped_permission_is_an_error_also_for_the_owner(owner: StaffUser) -> None:
    with pytest.raises(UnknownPermissionError):
        has_permission(owner, "offers.sned")


def test_lines_of_a_person_are_the_ones_switched_on(owner: StaffUser) -> None:
    user = person(Role.SALES)
    for line, enabled in (("BIZNES", True), ("SKLEPY", True), ("SKLEPY", False)):
        change_access(
            user, Switch(SwitchKind.LINE, line), enabled=enabled, actor=owner, clock=CLOCK
        )

    assert switched_on(user, SwitchKind.LINE) == {"BIZNES"}


def test_change_of_access_records_who_whom_what_and_when(owner: StaffUser) -> None:
    user = person(Role.SALES)

    change_access(user, Switch(SwitchKind.LINE, "BIZNES"), enabled=True, actor=owner, clock=CLOCK)
    change_access(user, Switch(SwitchKind.LINE, "BIZNES"), enabled=False, actor=owner, clock=CLOCK)

    first, second = SecurityEvent.objects.order_by("id")
    assert (first.type, first.actor, first.subject) == ("access.changed", owner, user)
    assert first.occurred_at == NOW
    assert first.details == {"kind": "LINE", "target": "BIZNES", "before": None, "after": True}
    assert second.details == {"kind": "LINE", "target": "BIZNES", "before": True, "after": False}


def test_setting_the_same_value_again_leaves_no_second_trace(owner: StaffUser) -> None:
    user = person(Role.SALES)

    for _ in range(2):
        change_access(user, Switch(SwitchKind.EXPORT), enabled=True, actor=owner, clock=CLOCK)

    assert SecurityEvent.objects.count() == 1


@pytest.mark.parametrize("role", [Role.SALES, Role.SHOP, Role.TIME_ONLY])
def test_person_cannot_widen_their_own_access(role: Role) -> None:
    user = person(role)

    with pytest.raises(AccessDeniedError):
        change_access(user, Switch(SwitchKind.EXPORT), enabled=True, actor=user, clock=CLOCK)

    assert not AccessSwitch.objects.exists()
    assert not SecurityEvent.objects.exists()


@pytest.mark.parametrize(
    ("kind", "target"),
    [(SwitchKind.LINE, ""), (SwitchKind.MODULE, ""), (SwitchKind.EXPORT, "BIZNES")],
)
def test_switch_without_a_meaning_is_refused(kind: SwitchKind, target: str) -> None:
    with pytest.raises(InvalidSwitchTargetError):
        Switch(kind, target)
