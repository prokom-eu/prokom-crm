import pytest
from django.db import IntegrityError

from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK, NOW, staff
from core.events.models import Event
from core.permissions.application.access import (
    AccessDeniedError,
    has_line,
    has_permission,
    lines_switched_on,
    permissions_of,
    require_permission,
)
from core.permissions.application.switches import change_access
from core.permissions.models import AccessSwitch
from core.permissions.registry import UnknownPermissionError, registry
from core.permissions.roles import Role
from core.permissions.switches import InvalidSwitchTargetError, Switch, SwitchKind

pytestmark = pytest.mark.django_db
PURCHASE_PRICES = Switch(SwitchKind.PURCHASE_PRICES)
EXPORT = Switch(SwitchKind.EXPORT)


@pytest.fixture
def owner() -> StaffUser:
    return staff("szef@example.test", role=Role.OWNER)


def person(role: Role) -> StaffUser:
    return staff("anna@example.test", role=role)


@pytest.mark.parametrize(
    ("role", "allowed"),
    [
        (
            Role.OWNER,
            {
                "access.manage",
                "ai_gateway.use",
                "bridge.deliver",
                "bridge.manage",
                "capture.oversee",
                "capture.use",
                "cases.assign",
                "cases.edit",
                "cases.view",
                "tasks.edit",
                "tasks.view",
                "today.oversee",
                "today.view",
                "catalog.edit",
                "catalog.set_rates",
                "catalog.view",
                "catalog.view_cost",
                "customers.edit",
                "customers.view",
                "feedback.send",
                "files.use",
                "search.use",
                "modules.manage",
                "proposals.use",
                "settings.manage",
                "offers.approve",
                "offers.edit",
                "offers.send",
                "offers.send_unapproved",
                "offers.view",
                "offers.view_cost",
                "customers.export",
            },
        ),
        (
            Role.SALES,
            {
                "capture.use",
                "cases.edit",
                "cases.view",
                "tasks.edit",
                "tasks.view",
                "today.view",
                "catalog.edit",
                "catalog.view",
                "catalog.view_cost",
                "customers.edit",
                "customers.view",
                "feedback.send",
                "files.use",
                "search.use",
                "offers.edit",
                "offers.send",
                "offers.view",
                "offers.view_cost",
                "proposals.use",
            },
        ),
        (Role.SHOP, {"catalog.view", "feedback.send", "files.use", "search.use"}),
        (Role.TIME_ONLY, {"feedback.send"}),
    ],
)
def test_role_gives_exactly_these_permissions(role: Role, allowed: set[str]) -> None:
    user = person(role)

    assert permissions_of(user) == allowed
    assert {p.code for p in registry if has_permission(user, p.code)} == allowed


def test_switch_gives_a_permission_the_role_does_not(owner: StaffUser) -> None:
    seller = person(Role.SHOP)

    change_access(seller, PURCHASE_PRICES, enabled=True, actor=owner, clock=CLOCK)

    assert permissions_of(seller) == {
        "catalog.view",
        "catalog.view_cost",
        "feedback.send",
        "files.use",
        "search.use",
        "offers.view_cost",
    }
    assert has_permission(seller, "offers.view_cost")


def test_switch_takes_away_a_permission_of_the_role(owner: StaffUser) -> None:
    salesperson = person(Role.SALES)

    change_access(salesperson, PURCHASE_PRICES, enabled=False, actor=owner, clock=CLOCK)

    assert permissions_of(salesperson) == {
        "capture.use",
        "cases.edit",
        "cases.view",
        "tasks.edit",
        "tasks.view",
        "today.view",
        "catalog.edit",
        "catalog.view",
        "customers.edit",
        "customers.view",
        "feedback.send",
        "files.use",
        "search.use",
        "offers.edit",
        "offers.send",
        "offers.view",
        "proposals.use",
    }
    assert not has_permission(salesperson, "offers.view_cost")


def test_switch_of_one_person_does_not_help_another(owner: StaffUser) -> None:
    seller = person(Role.SHOP)
    other = staff("piotr@example.test", role=Role.SHOP)

    change_access(seller, EXPORT, enabled=True, actor=owner, clock=CLOCK)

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


def test_switch_never_limits_the_owner(owner: StaffUser) -> None:
    change_access(owner, PURCHASE_PRICES, enabled=False, actor=owner, clock=CLOCK)

    assert has_permission(owner, "offers.view_cost")


def test_removed_switch_gives_the_decision_back_to_the_role(owner: StaffUser) -> None:
    user = person(Role.SALES)
    change_access(user, PURCHASE_PRICES, enabled=False, actor=owner, clock=CLOCK)

    change_access(user, PURCHASE_PRICES, enabled=None, actor=owner, clock=CLOCK)

    assert has_permission(user, "offers.view_cost")
    last = Event.objects.order_by("id").last()
    assert last
    assert last.payload["before"] == {"enabled": False}
    assert last.payload["after"] == {"enabled": None}


def test_switches_are_independent(owner: StaffUser) -> None:
    """Neither another person nor another kind counts as "already set"."""
    anna, piotr = person(Role.SHOP), staff("piotr@example.test", role=Role.SHOP)
    untouched = staff("ewa@example.test", role=Role.SHOP)

    change_access(anna, EXPORT, enabled=True, actor=owner, clock=CLOCK)
    change_access(anna, PURCHASE_PRICES, enabled=True, actor=owner, clock=CLOCK)
    change_access(piotr, EXPORT, enabled=True, actor=owner, clock=CLOCK)

    assert permissions_of(anna) - permissions_of(untouched) == {
        "catalog.view_cost",
        "customers.export",
        "offers.view_cost",
    }
    assert permissions_of(piotr) - permissions_of(untouched) == {"customers.export"}
    assert Event.objects.count() == 3


def test_person_works_in_the_lines_switched_on_for_them(owner: StaffUser) -> None:
    anna, piotr = person(Role.SALES), staff("piotr@example.test")
    for user, line in ((anna, "BIZNES"), (anna, "SKLEPY"), (piotr, "SERWIS")):
        change_access(user, Switch(SwitchKind.LINE, line), enabled=True, actor=owner, clock=CLOCK)
    change_access(anna, EXPORT, enabled=True, actor=owner, clock=CLOCK)

    assert lines_switched_on(anna) == {"BIZNES", "SKLEPY"}
    assert has_line(anna, "BIZNES")
    assert not has_line(anna, "SERWIS")


def test_owner_works_in_every_line(owner: StaffUser) -> None:
    assert has_line(owner, "BIZNES")


@pytest.mark.parametrize("role", [Role.SALES, Role.OWNER])
def test_disabled_account_works_in_no_line(role: Role) -> None:
    user = staff(role=role, is_active=False)
    AccessSwitch.objects.create(user=user, kind=SwitchKind.LINE, target="BIZNES", enabled=True)

    assert not has_line(user, "BIZNES")
    assert lines_switched_on(user) == frozenset()


@pytest.mark.parametrize(("kind", "target"), [("LINE", ""), ("EXPORT", "BIZNES")])
def test_database_refuses_a_switch_without_a_meaning(kind: str, target: str) -> None:
    """Such a row would be skipped, and the role would decide instead of the person."""
    with pytest.raises(IntegrityError):
        AccessSwitch.objects.create(user=staff(), kind=kind, target=target, enabled=False)


def test_line_switched_off_is_gone(owner: StaffUser) -> None:
    user = person(Role.SALES)
    for line, enabled in (("BIZNES", True), ("SKLEPY", True), ("SKLEPY", False)):
        change_access(
            user, Switch(SwitchKind.LINE, line), enabled=enabled, actor=owner, clock=CLOCK
        )

    assert lines_switched_on(user) == {"BIZNES"}


def test_change_of_access_records_who_whom_what_and_when(owner: StaffUser) -> None:
    user = person(Role.SALES)

    change_access(user, Switch(SwitchKind.LINE, "BIZNES"), enabled=True, actor=owner, clock=CLOCK)
    change_access(user, Switch(SwitchKind.LINE, "BIZNES"), enabled=False, actor=owner, clock=CLOCK)

    line = {"kind": "LINE", "target": "BIZNES"}
    first, second = Event.objects.order_by("id")
    assert (first.type, first.actor_kind, first.actor_id) == ("access.changed", "human", owner.pk)
    assert (first.subject_kind, first.subject_id) == ("staff_user", user.pk)
    assert first.occurred_at == NOW
    unset, on, off = ({"enabled": value} for value in (None, True, False))
    assert first.payload == {"data": line, "before": unset, "after": on}
    assert second.payload == {"data": line, "before": on, "after": off}


def test_setting_the_same_value_again_leaves_no_second_trace(owner: StaffUser) -> None:
    user = person(Role.SALES)

    for _ in range(2):
        change_access(user, EXPORT, enabled=True, actor=owner, clock=CLOCK)

    assert Event.objects.count() == 1


@pytest.mark.parametrize("role", [Role.SALES, Role.SHOP, Role.TIME_ONLY])
def test_person_cannot_widen_their_own_access(role: Role) -> None:
    user = person(role)

    with pytest.raises(AccessDeniedError):
        change_access(user, EXPORT, enabled=True, actor=user, clock=CLOCK)

    assert not AccessSwitch.objects.exists()
    assert not Event.objects.exists()


@pytest.mark.parametrize(
    ("kind", "target"),
    [(SwitchKind.LINE, ""), (SwitchKind.EXPORT, "BIZNES")],
)
def test_switch_without_a_meaning_is_refused(kind: SwitchKind, target: str) -> None:
    with pytest.raises(InvalidSwitchTargetError):
        Switch(kind, target)
