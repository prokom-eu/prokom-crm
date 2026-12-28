"""KA2 of step 0.5: the API of a module that is off answers 404 to everybody (docs/05 §6)."""

from collections.abc import Iterator
from typing import Any

import pytest
from django.test import override_settings
from django.urls import include, path
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.api import public_endpoints
from core.auth.tests.browser import Browser, logged_in
from core.auth.tests.builders import staff
from core.modules.tests.builders import register_examples, turn
from core.permissions.api.permissions import LoggedIn, RequirePermission
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


class CustomersView(APIView):
    # An app keeps its views in its own package, and this is how the core knows the module.
    __module__ = "apps.customers.api.views"
    permission_classes: Any = (RequirePermission,)
    required_permission = "customers.view"

    def get(self, _request: Request) -> Response:
        return Response(["Firma Testowa"])

    def post(self, _request: Request) -> Response:
        return Response(status=201)


urlpatterns = [
    path("", include("config.urls")),
    path("customers", CustomersView.as_view()),
    path("own", CustomersView.as_view(permission_classes=[LoggedIn])),
    path("public", CustomersView.as_view(permission_classes=APIView.permission_classes)),
]


@pytest.fixture(autouse=True)
def example_api(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    register_examples(monkeypatch)
    listed = public_endpoints.PUBLIC_ENDPOINTS | {"public"}
    monkeypatch.setattr(public_endpoints, "PUBLIC_ENDPOINTS", listed)
    with override_settings(ROOT_URLCONF=__name__):
        yield


@pytest.mark.parametrize("address", ["/customers", "/own"])
@pytest.mark.parametrize("role", [Role.SALES, Role.SHOP, Role.OWNER])
def test_endpoints_do_not_exist_for_anybody(role: Role, address: str) -> None:
    browser = logged_in(staff(role=role))[0]
    token = {"X-CSRFToken": browser.cookies["csrftoken"].value, "Origin": browser.origin}

    turn("customers", on=False)
    answers = [browser.get(address), browser.post(address, headers=token)]

    assert [answer.status_code for answer in answers] == [404, 404]
    assert [answer.json()["code"] for answer in answers] == ["not_found", "not_found"]


def test_data_waits_for_the_module_to_come_back() -> None:
    user = staff()
    browser = logged_in(user)[0]
    turn("customers", on=False)
    assert browser.get("/customers").status_code == 404

    turn("customers", on=True, user=user)

    assert browser.get("/customers").json() == ["Firma Testowa"]


def test_public_endpoint_does_not_exist_either() -> None:
    assert Browser().get("/public").status_code == 200

    turn("customers", on=False)

    assert Browser().get("/public").status_code == 404


def test_stranger_does_not_learn_which_modules_are_off() -> None:
    before = Browser().get("/customers")

    turn("customers", on=False)
    after = Browser().get("/customers")

    assert (before.status_code, after.status_code) == (401, 401)
    assert before.json() == after.json()


def test_module_nobody_registered_fails_instead_of_answering(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    browser = logged_in(staff())[0]
    browser.raise_request_exception = False
    monkeypatch.setattr(CustomersView, "__module__", "apps.forgotten.api.views")

    assert browser.get("/customers").status_code == 500
