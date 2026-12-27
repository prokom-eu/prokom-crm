"""The API refuses by default; public endpoints are one explicit list (docs/21 §3)."""

import pytest
from django.http import HttpRequest, HttpResponse
from django.test import override_settings
from django.urls import get_resolver, path
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.views import APIView

from core.api import public_endpoints
from core.api.checks import undeclared_public_views
from core.api.permissions import DenyUnlessPublic


class ForgottenView(APIView):
    """A developer forgot to declare a permission."""

    def get(self, _request: Request) -> Response:
        return Response({"customers": ["secret"]})


class OpenedByHandView(ForgottenView):
    """A developer opened the endpoint without adding it to the public list."""

    permission_classes = (AllowAny,)


class NoPermissionsView(ForgottenView):
    permission_classes = ()


def plain_django_view(_request: HttpRequest) -> HttpResponse:
    """Bypasses DRF, so the default permission does not protect it."""
    return HttpResponse("secret")


urlpatterns = [
    path("forgotten", ForgottenView.as_view(), name="forgotten"),
    path("opened", OpenedByHandView.as_view(), name="opened"),
    path("empty", NoPermissionsView.as_view(), name="empty"),
    path("opened-in-url", ForgottenView.as_view(permission_classes=()), name="opened-in-url"),
    path("plain", plain_django_view, name="plain"),
    path("unnamed", ForgottenView.as_view()),
]


@pytest.mark.parametrize("url", ["/forgotten", "/unnamed"])
@override_settings(ROOT_URLCONF=__name__)
def test_endpoint_without_a_declared_permission_refuses(url: str) -> None:
    response = APIClient().get(url)

    assert response.status_code == 403
    assert "secret" not in response.content.decode()


def test_broken_permission_check_refuses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(public_endpoints, "PUBLIC_ENDPOINTS", None)

    response = APIClient(raise_request_exception=False).get("/api/v1/health")

    assert response.status_code != 200


def test_system_check_stops_a_view_opened_outside_the_public_list() -> None:
    opened = undeclared_public_views(get_resolver(__name__))

    assert opened == ["empty", "opened", "opened-in-url", "plain"]


def test_real_api_has_no_view_opened_outside_the_public_list() -> None:
    assert undeclared_public_views(get_resolver()) == []


def test_list_of_public_endpoints_is_exactly_this() -> None:
    assert frozenset({"health"}) == public_endpoints.PUBLIC_ENDPOINTS


def test_default_permission_is_refusal() -> None:
    assert APIView.permission_classes == [DenyUnlessPublic]
