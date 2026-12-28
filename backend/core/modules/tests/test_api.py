"""KA2 of step 0.5: a module that is off leaves the menu, and its endpoints answer 404."""

from collections.abc import Iterator

import pytest
from django.test import override_settings
from django.urls import include, path
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.api import public_endpoints
from core.auth.models import StaffUser
from core.auth.tests.browser import Browser, logged_in
from core.auth.tests.builders import NOW, staff
from core.modules.models import ModuleSwitch
from core.permissions.api.permissions import RequirePermission
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db
MENU = "/api/v1/menu"


class CustomersView(APIView):
    # An app keeps its views in its own package, and this is how the core knows the module.
    __module__ = "apps.customers.api.views"
    permission_classes = (RequirePermission,)
    required_permission = "customers.view"

    def get(self, _request: Request) -> Response:
        return Response(["Firma Testowa"])

    def post(self, _request: Request) -> Response:
        return Response(status=201)


class PublicCustomersView(CustomersView):
    __module__ = "apps.customers.api.views"
    permission_classes = APIView.permission_classes


urlpatterns = [
    path("", include("config.urls")),
    path("customers", CustomersView.as_view()),
    path("public", PublicCustomersView.as_view()),
]


@pytest.fixture(autouse=True)
def example_api(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    listed = public_endpoints.PUBLIC_ENDPOINTS | {"public"}
    monkeypatch.setattr(public_endpoints, "PUBLIC_ENDPOINTS", listed)
    with override_settings(ROOT_URLCONF=__name__):
        yield


def browser_of(role: Role) -> tuple[Browser, StaffUser]:
    user = staff(role=role)
    return logged_in(user)[0], user


def turn(module: str, *, on: bool, user: StaffUser | None = None) -> None:
    boss = StaffUser.objects.order_by("id").first() or staff("szef@example.test")
    ModuleSwitch.objects.create(
        module=module, user=user, enabled=on, changed_by=boss, changed_at=NOW
    )


def test_menu_follows_the_order_of_areas_and_the_rights_of_the_person() -> None:
    sales = {
        "code": "sales",
        "name": "Sprzedaż",
        "items": [{"module": "customers", "label": "Klienci", "path": "/klienci"}],
    }
    today = {
        "code": "today",
        "name": "Dziś",
        "items": [{"module": "today", "label": "Dziś", "path": "/dzis"}],
    }

    assert browser_of(Role.SALES)[0].get(MENU).json() == {"areas": [today, sales]}


def test_missing_right_and_module_that_is_off_look_the_same_in_the_menu() -> None:
    shop = logged_in(staff("sklep@example.test", role=Role.SHOP))[0]
    without_right = shop.get(MENU).json()
    browser, _ = browser_of(Role.SALES)

    turn("customers", on=False)

    assert browser.get(MENU).json() == without_right


def test_nobody_logged_in_gets_no_menu() -> None:
    assert Browser().get(MENU).status_code == 401


@pytest.mark.parametrize("role", [Role.SALES, Role.SHOP, Role.OWNER])
def test_endpoints_of_a_module_that_is_off_do_not_exist(role: Role) -> None:
    browser, _ = browser_of(role)
    missing = browser.get("/api/v1/nothing")

    turn("customers", on=False)
    answers = [browser.get("/customers"), browser.send("../../../customers")]

    assert [answer.status_code for answer in answers] == [404, 404]
    assert answers[0].json()["code"] == "not_found"
    assert missing.status_code == 404


def test_data_waits_for_the_module_to_come_back() -> None:
    browser, user = browser_of(Role.SALES)
    turn("customers", on=False)

    turn("customers", on=True, user=user)

    assert browser.get("/customers").json() == ["Firma Testowa"]


def test_public_endpoint_of_a_module_that_is_off_does_not_exist() -> None:
    assert Browser().get("/public").status_code == 200

    turn("customers", on=False)

    assert Browser().get("/public").status_code == 404


def test_stranger_does_not_learn_which_modules_are_off() -> None:
    before = Browser().get("/customers")

    turn("customers", on=False)
    after = Browser().get("/customers")

    assert (before.status_code, after.status_code) == (401, 401)
    assert before.content == after.content


def test_menu_asks_the_database_a_fixed_number_of_times(
    django_assert_max_num_queries: object,
) -> None:
    browser, _ = browser_of(Role.SALES)

    with django_assert_max_num_queries(4):  # type: ignore[operator]  # why: a fixture of pytest-django without a type
        browser.get(MENU)
