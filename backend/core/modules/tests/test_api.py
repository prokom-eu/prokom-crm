"""The menu holds only what the person can open (docs/17 §4)."""

import pytest
from pytest_django import DjangoAssertNumQueries

from core.auth.tests.browser import Browser, logged_in
from core.auth.tests.builders import staff
from core.modules.tests.builders import turn
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db
MENU = "/api/v1/menu"

TODAY_AREA = {
    "code": "today",
    "name": "Dziś",
    "items": [{"module": "today", "label": "Dziś", "path": "/dzis"}],
}
SALES_AREA = {
    "code": "sales",
    "name": "Sprzedaż",
    "items": [{"module": "customers", "label": "Klienci", "path": "/klienci"}],
}


def menu_seen_by(role: Role) -> object:
    return logged_in(staff(f"{role.lower()}@example.test", role=role))[0].get(MENU).json()


def test_menu_follows_the_order_of_areas() -> None:
    assert menu_seen_by(Role.SALES) == {"areas": [TODAY_AREA, SALES_AREA]}


def test_item_without_the_right_is_missing() -> None:
    assert menu_seen_by(Role.SHOP) == {"areas": [TODAY_AREA]}


def test_module_that_is_off_is_missing_also_for_the_owner() -> None:
    turn("customers", on=False)

    assert menu_seen_by(Role.OWNER) == {"areas": [TODAY_AREA]}


def test_menu_asks_the_database_a_fixed_number_of_times(
    django_assert_max_num_queries: DjangoAssertNumQueries,
) -> None:
    browser = logged_in(staff())[0]

    with django_assert_max_num_queries(4):
        browser.get(MENU)


def test_nobody_logged_in_gets_no_menu() -> None:
    assert Browser().get(MENU).status_code == 401
