"""The API refuses by default; public endpoints are one explicit list (docs/21 §3)."""

from functools import wraps
from typing import Any

import pytest
from django.http import HttpRequest, HttpResponse
from django.test import override_settings
from django.urls import URLPattern, URLResolver, get_resolver, include, path, re_path
from rest_framework.authentication import BasicAuthentication
from rest_framework.permissions import (
    AllowAny,
    BasePermission,
    IsAuthenticated,
    IsAuthenticatedOrReadOnly,
)
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.views import APIView

from core.api import public_endpoints
from core.api.checks import APPROVED_PERMISSIONS, undeclared_public_views
from core.api.permissions import DenyUnlessPublic
from core.modules.tests.builders import register_examples
from core.permissions.api.permissions import LoggedIn, RequirePermission


class ForgottenView(APIView):
    """A developer forgot to declare a permission."""

    required_permission: object = None

    def get(self, _request: Request) -> Response:
        return Response({"customers": ["secret"]})


class OpenedByHandView(ForgottenView):
    """A developer opened the endpoint without adding it to the public list."""

    permission_classes = (AllowAny,)


class NoPermissionsView(ForgottenView):
    permission_classes = ()


class AllowAnySubclass(AllowAny):
    pass


class OnlyObjectPermission(BasePermission):
    """The easiest mistake: the record is protected, the list is not."""

    def has_object_permission(self, _request: Request, _view: APIView, _obj: object) -> bool:
        return False


class OverriddenGetPermissions(ForgottenView):
    def get_permissions(self) -> list[BasePermission]:
        return []


class OverriddenCheck(ForgottenView):
    def check_permissions(self, _request: Request) -> None:
        return None


class OverriddenInitial(ForgottenView):
    def initial(self, request: Request, *args: Any, **kwargs: Any) -> None:  # noqa: ARG002 why: DRF signature
        return None


def answer(*_args: Any, **_kwargs: Any) -> HttpResponse:
    return HttpResponse("secret")


def plain_django_view(_request: HttpRequest) -> HttpResponse:
    """Bypasses DRF, so the default permission does not protect it."""
    return HttpResponse("secret")


def resolver_of(*patterns: URLPattern | URLResolver) -> URLResolver:
    module = type("Urls", (), {"urlpatterns": list(patterns)})
    return get_resolver(module)  # type: ignore[arg-type]  # why: Django accepts any object with urlpatterns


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

    assert response.status_code == 401
    assert "secret" not in response.content.decode()


def test_broken_permission_check_refuses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(public_endpoints, "PUBLIC_ENDPOINTS", None)

    response = APIClient(raise_request_exception=False).get("/api/v1/health")

    assert response.status_code != 200


def test_system_check_stops_a_view_opened_outside_the_public_list() -> None:
    opened = undeclared_public_views(get_resolver(__name__))

    assert opened == ["empty", "opened", "opened-in-url", "plain"]


@pytest.mark.parametrize(
    "permission",
    [
        AllowAny | IsAuthenticated,
        ~IsAuthenticated,
        AllowAnySubclass,
        BasePermission,
        OnlyObjectPermission,
        IsAuthenticatedOrReadOnly,
    ],
)
def test_system_check_stops_a_permission_outside_the_approved_list(permission: object) -> None:
    view = ForgottenView.as_view(permission_classes=[permission])

    assert undeclared_public_views(resolver_of(path("x", view))) == ["x"]


def test_view_with_a_registered_permission_is_accepted() -> None:
    view = ForgottenView.as_view(
        permission_classes=[RequirePermission], required_permission="access.manage"
    )

    assert undeclared_public_views(resolver_of(path("x", view))) == []


def test_system_check_stops_a_view_that_only_asks_for_logging_in() -> None:
    """Every employee could read everything; a permission has to be named."""
    view = ForgottenView.as_view(permission_classes=[LoggedIn])

    assert undeclared_public_views(resolver_of(path("customers", view))) == ["customers"]


@pytest.mark.parametrize("code", [None, "customers.veiw", 7])
def test_system_check_stops_a_permission_that_nobody_registered(code: object) -> None:
    view = ForgottenView.as_view(permission_classes=[RequirePermission], required_permission=code)

    assert undeclared_public_views(resolver_of(path("x", view))) == ["x"]


@pytest.mark.parametrize(
    "options", [{"permission_classes": [AllowAny]}, {"permission_classes": []}]
)
def test_public_address_does_not_excuse_an_open_permission(options: dict[str, Any]) -> None:
    """Such a view would also answer when its module is turned off."""
    view = include([path("v1/health", ForgottenView.as_view(**options))])

    assert undeclared_public_views(resolver_of(path("api/", view))) == ["api/v1/health"]


def test_system_check_stops_a_view_of_the_core_that_serves_an_app(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The module is known from the package of the view, so this one could not be turned off."""
    register_examples(monkeypatch)
    view = ForgottenView.as_view(
        permission_classes=[RequirePermission], required_permission="customers.view"
    )

    assert undeclared_public_views(resolver_of(path("x", view))) == ["x"]
    monkeypatch.setattr(ForgottenView, "__module__", "apps.customers.api.views")
    assert undeclared_public_views(resolver_of(path("x", view))) == []


def test_system_check_stops_a_view_with_its_own_way_of_logging_in() -> None:
    view = ForgottenView.as_view(
        permission_classes=[RequirePermission],
        required_permission="access.manage",
        authentication_classes=[BasicAuthentication],
    )

    assert undeclared_public_views(resolver_of(path("x", view))) == ["x"]


@pytest.mark.parametrize("view", [OverriddenGetPermissions, OverriddenCheck, OverriddenInitial])
def test_system_check_stops_a_view_that_replaces_the_permission_check(view: type[APIView]) -> None:
    assert undeclared_public_views(resolver_of(path("x", view.as_view()))) == ["x"]


@pytest.mark.parametrize("method", ["permission_denied", "dispatch", "handle_exception", "setup"])
def test_system_check_stops_a_view_that_answers_around_the_check(method: str) -> None:
    view: type[APIView] = type("Sneaky", (ForgottenView,), {method: answer})

    assert undeclared_public_views(resolver_of(path("x", view.as_view()))) == ["x"]


def test_system_check_stops_a_permission_check_replaced_in_the_url() -> None:
    view = ForgottenView.as_view(get_permissions=list)

    assert undeclared_public_views(resolver_of(path("x", view))) == ["x"]


def test_system_check_stops_a_decorator_that_pretends_to_be_the_view() -> None:
    """`wraps` copies the attributes of the view, but the decorator answers instead of it."""
    guarded = ForgottenView.as_view(
        permission_classes=[RequirePermission], required_permission="access.manage"
    )
    decorated = wraps(guarded)(answer)

    assert undeclared_public_views(resolver_of(path("x", decorated))) == ["x"]


def test_system_check_stops_a_regular_expression_equal_to_a_public_address() -> None:
    """Without anchors it also answers at /zzz/api/v1/health/customers."""
    impostor = include([re_path("api/v1/health", ForgottenView.as_view())])

    assert undeclared_public_views(resolver_of(path("", impostor))) == ["api/v1/health"]


# A public endpoint is an address, so another view named like a public one stays closed.
IMPOSTORS = [
    path("bridge/", include([path("health", ForgottenView.as_view(), name="health")])),
    path("bridge/", include([path("health", ForgottenView.as_view())])),
]


@pytest.mark.parametrize("impostor", IMPOSTORS)
def test_view_named_like_a_public_one_refuses(impostor: URLResolver) -> None:
    with override_settings(ROOT_URLCONF=type("Urls", (), {"urlpatterns": [impostor]})):
        response = APIClient().get("/bridge/health")

    assert response.status_code == 401


@pytest.mark.parametrize(
    "impostor",
    [
        path("bridge/", include([path("health", plain_django_view)])),
        path("customers", plain_django_view, name="health"),
        path("customers", OpenedByHandView.as_view(), name="health"),
    ],
)
def test_system_check_is_not_fooled_by_a_public_name(impostor: URLPattern | URLResolver) -> None:
    assert len(undeclared_public_views(resolver_of(impostor))) == 1


def test_real_api_has_no_view_opened_outside_the_public_list() -> None:
    assert undeclared_public_views(get_resolver()) == []


def test_list_of_public_endpoints_is_exactly_this() -> None:
    assert {
        "api/v1/health",
        "api/v1/auth/session",
        "api/v1/auth/login",
        "api/v1/auth/logout",
        "api/v1/auth/second-factor/totp",
        "api/v1/auth/second-factor/recovery-code",
        "api/v1/auth/second-factor/passkey/options",
        "api/v1/auth/second-factor/passkey",
        "api/v1/auth/enrollment/totp",
        "api/v1/auth/enrollment/totp/confirm",
        "api/public/v1/offer",
    } == public_endpoints.PUBLIC_ENDPOINTS


def test_list_of_endpoints_of_the_own_account_is_exactly_this() -> None:
    assert {
        "api/v1/auth/me",
        "api/v1/auth/password",
        "api/v1/auth/recovery-codes",
        "api/v1/auth/second-factor/reset",
        "api/v1/auth/passkeys",
        "api/v1/auth/passkeys/options",
        "api/v1/auth/passkeys/<uuid:pk>",
        "api/v1/menu",
        "api/v1/me/preferences",
        "api/v1/notifications",
        "api/v1/notifications/read",
    } == public_endpoints.OWN_ACCOUNT_ENDPOINTS


def test_list_of_endpoints_for_programs_is_exactly_this() -> None:
    assert {"api/bridge/v1/batches"} == public_endpoints.MACHINE_ENDPOINTS


def test_list_of_approved_permissions_is_exactly_this() -> None:
    assert {DenyUnlessPublic, LoggedIn, RequirePermission} == set(APPROVED_PERMISSIONS)


def test_default_permission_is_refusal() -> None:
    assert APIView.permission_classes == [DenyUnlessPublic]
