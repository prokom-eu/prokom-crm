"""One format of errors, and nothing in it that the user should not see (docs/03 §6)."""

from typing import Any

import pytest
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.test import override_settings
from django.urls import path
from rest_framework.exceptions import ValidationError
from rest_framework.renderers import JSONRenderer
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.views import APIView

from core.api.problems import exception_handler
from core.api.serializers import StrictSerializer
from core.domain.errors import DomainError


class SecretError(DomainError, code="example_secret"):
    pass


class SuspiciousRefusal(PermissionDenied):
    pass


ERRORS = {
    "domain": SecretError(purchase_price="100.00"),
    "missing": Http404("no such customer: Anna"),
    "refused": PermissionDenied("the record belongs to Anna"),
    "refused by a kind": SuspiciousRefusal("the record belongs to Anna"),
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


@pytest.mark.parametrize("name", ["refused", "refused by a kind"])
def test_text_of_a_refusal_stays_on_the_server(name: str) -> None:
    response = APIClient().get(f"/fail/{name}")

    assert (response.status_code, response.json()["code"]) == (403, "permission_denied")
    assert "Anna" not in response.content.decode()


def test_refusal_is_logged_with_the_route_and_without_the_address(
    caplog: pytest.LogCaptureFixture,
) -> None:
    APIClient().get("/fail/refused?email=anna@example.test")

    entry = str(next(r.msg for r in caplog.records if "request_refused" in str(r.msg)))
    assert "fail/<str:name>" in entry
    assert "example.test" not in entry


def test_nobody_logged_in_is_told_how_to_log_in() -> None:
    """Without this header HTTP does not allow the answer 401."""
    with override_settings(ROOT_URLCONF="config.urls"):
        response = APIClient().get("/api/v1/auth/me")

    assert (response.status_code, response.headers["WWW-Authenticate"]) == (401, "Session")


def test_form_errors_name_the_fields() -> None:
    response = APIClient().get("/fail/form")

    assert response.status_code == 400
    assert response.json()["errors"] == {"name": ["To pole jest wymagane."]}


@pytest.mark.parametrize(
    ("detail", "errors"),
    [
        (
            {"card": {"name": ["Za długa."], "lines": {0: ["Nie ma takiej."]}}},
            {"card.name": ["Za długa."], "card.lines.0": ["Nie ma takiej."]},
        ),
        ({"rows": [{}, {"city": ["Pusta."]}]}, {"rows.1.city": ["Pusta."]}),
        ({"name": "Za długa."}, {"name": ["Za długa."]}),
        (["Zły zapis."], {"non_field_errors": ["Zły zapis."]}),
    ],
)
def test_errors_of_nested_fields_are_one_flat_list(detail: Any, errors: object) -> None:
    """The contract promises texts for each field, and the form of the screen trusts it."""
    answer = exception_handler(ValidationError(detail), {})

    assert answer is not None
    assert answer.data["errors"] == errors


def test_unknown_field_with_a_broken_name_is_an_ordinary_mistake() -> None:
    with pytest.raises(ValidationError) as caught:
        StrictSerializer(data={"\ud800": 1}).is_valid(raise_exception=True)

    answer = exception_handler(caught.value, {})

    assert answer is not None
    assert JSONRenderer().render(answer.data)
