"""One format of errors, and nothing in it that the user should not see (docs/03 §7)."""

import pytest
from django.http import Http404
from django.test import override_settings
from django.urls import path
from rest_framework.exceptions import ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.views import APIView

from core.domain.errors import DomainError


class SecretError(DomainError, code="example_secret"):
    pass


ERRORS = {
    "domain": SecretError(purchase_price="100.00"),
    "missing": Http404("no such customer: Anna"),
    "form": ValidationError({"name": ["To pole jest wymagane."]}),
}


class FailingView(APIView):
    authentication_classes = ()
    permission_classes = ()

    def get(self, _request: Request, name: str) -> Response:
        raise ERRORS[name]


urlpatterns = [path("fail/<str:name>", FailingView.as_view())]


@pytest.fixture(autouse=True)
def example_urls() -> object:
    with override_settings(ROOT_URLCONF=__name__):
        yield


def test_error_nobody_described_shows_its_code_and_hides_its_data() -> None:
    response = APIClient().get("/fail/domain")

    assert response.status_code == 400
    assert response.json()["code"] == "example_secret"
    assert "100.00" not in response.content.decode()
    assert "purchase_price" not in response.content.decode()


def test_missing_page_has_the_same_format() -> None:
    response = APIClient().get("/fail/missing")

    assert (response.status_code, response.json()["code"]) == (404, "not_found")
    assert response.headers["Content-Type"] == "application/problem+json"
    assert "Anna" not in response.content.decode()


def test_form_errors_name_the_fields() -> None:
    response = APIClient().get("/fail/form")

    assert response.status_code == 400
    assert response.json()["errors"] == {"name": ["To pole jest wymagane."]}
