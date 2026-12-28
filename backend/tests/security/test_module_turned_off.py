"""KA2 of step 0.5: the API of a module that is off answers 404 to everybody (docs/05 §6)."""

from collections.abc import Iterator

import pytest
from django.test import override_settings
from django.urls import URLPattern, include, path
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.actions.application.context import Context
from core.actions.tests.example import codes
from core.api import public_endpoints
from core.api.checks import APPROVED_PERMISSIONS
from core.api.permissions import DenyUnlessPublic
from core.auth.tests.browser import Browser, logged_in
from core.auth.tests.builders import CLOCK, staff
from core.modules.application.commands import switch_module
from core.modules.tests.builders import register_examples, turn
from core.permissions.api.permissions import RequirePermission
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


class CustomersView(APIView):
    # An app keeps its views in its own package, and this is how the core knows the module.
    __module__ = "apps.customers.api.views"
    required_permission = "customers.view"

    def get(self, _request: Request) -> Response:
        return Response(codes())

    def post(self, _request: Request) -> Response:
        return Response(status=201)


def view_with(permission: type[BasePermission]) -> URLPattern:
    return path(permission.__name__, CustomersView.as_view(permission_classes=[permission]))


# Every permission the core accepts, so a new one cannot forget about the modules.
urlpatterns = [path("", include("config.urls")), *map(view_with, APPROVED_PERMISSIONS)]
CUSTOMERS = f"/{RequirePermission.__name__}"


@pytest.fixture(autouse=True)
def example_api(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    register_examples(monkeypatch)
    listed = public_endpoints.PUBLIC_ENDPOINTS | {DenyUnlessPublic.__name__}
    monkeypatch.setattr(public_endpoints, "PUBLIC_ENDPOINTS", listed)
    with override_settings(ROOT_URLCONF=__name__):
        yield


@pytest.mark.parametrize("permission", APPROVED_PERMISSIONS)
@pytest.mark.parametrize("role", [Role.SALES, Role.OWNER])
def test_endpoints_do_not_exist_for_anybody(role: Role, permission: type[BasePermission]) -> None:
    browser = logged_in(staff(role=role))[0]
    token = {"X-CSRFToken": browser.cookies["csrftoken"].value, "Origin": browser.origin}
    address = f"/{permission.__name__}"
    assert browser.get(address).status_code == 200

    turn("customers", on=False)
    answers = [browser.get(address), browser.post(address, headers=token)]

    assert [answer.status_code for answer in answers] == [404, 404]
    assert [answer.json()["code"] for answer in answers] == ["not_found", "not_found"]


def test_data_waits_for_the_module_to_come_back() -> None:
    owner = staff(role=Role.OWNER)
    browser = logged_in(owner)[0]
    ctx = Context.for_person(owner, clock=CLOCK)
    before = codes()
    assert before

    switch_module(ctx, module="customers", enabled=False)
    assert browser.get(CUSTOMERS).status_code == 404
    switch_module(ctx, module="customers", enabled=True)

    assert browser.get(CUSTOMERS).json() == before


def test_public_endpoint_does_not_exist_for_a_stranger_either() -> None:
    address = f"/{DenyUnlessPublic.__name__}"
    assert Browser().get(address).status_code == 200

    turn("customers", on=False)

    assert Browser().get(address).status_code == 404


def test_stranger_does_not_learn_which_modules_are_off() -> None:
    before = Browser().get(CUSTOMERS)

    turn("customers", on=False)
    after = Browser().get(CUSTOMERS)

    assert (before.status_code, after.status_code) == (401, 401)
    assert before.json() == after.json()


def test_module_nobody_registered_fails_instead_of_answering(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    browser = logged_in(staff())[0]
    browser.raise_request_exception = False
    monkeypatch.setattr(CustomersView, "__module__", "apps.forgotten.api.views")

    assert browser.get(CUSTOMERS).status_code == 500
