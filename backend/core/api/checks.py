"""System check: nothing is open to anonymous users except the public list (docs/21 §3)."""

from collections.abc import Iterator
from typing import Any

from django.core.checks import CheckMessage, Error, Tags, register
from django.urls import URLPattern, URLResolver, get_resolver
from django.urls.resolvers import RoutePattern
from rest_framework.views import APIView

from core.api.machines import MachineOnly, MachineToken
from core.api.permissions import DenyUnlessPublic
from core.api.public_endpoints import (
    MACHINE_ENDPOINTS,
    OWN_ACCOUNT_ENDPOINTS,
    PUBLIC_ENDPOINTS,
)
from core.modules.registry import modules
from core.permissions.api.permissions import LoggedIn, RequirePermission
from core.permissions.registry import registry

# why: a list of allowed classes, because the ways to write an open permission cannot be counted
# (AllowAny | X, a subclass, a class with only has_object_permission).
APPROVED_PERMISSIONS = (DenyUnlessPublic, LoggedIn, RequirePermission)
# A view that replaces one of these methods decides about access outside `permission_classes`.
ACCESS_METHODS = (
    "setup",
    "dispatch",
    "initialize_request",
    "initial",
    "perform_authentication",
    "get_authenticators",
    "check_permissions",
    "get_permissions",
    "permission_denied",
    "handle_exception",
)


@register(Tags.security)
def public_views_are_listed(**_kwargs: Any) -> list[CheckMessage]:
    return [
        Error(
            f"Widok pod adresem „{route}” nie ma zatwierdzonego uprawnienia i nie jest publiczny.",
            hint=(
                "Użyj uprawnienia z APPROVED_PERMISSIONS (core/api/checks.py) "
                "albo dopisz adres w core/api/public_endpoints.py."
            ),
            id="core.E001",
        )
        for route in undeclared_public_views(get_resolver())
    ]


def undeclared_public_views(resolver: URLResolver) -> list[str]:
    """Addresses without approved access control.

    A public one needs it too: the default permission lets a stranger in only while the module is
    turned on.
    """
    return sorted(
        route
        for route, pattern, is_exact in _routes(resolver)
        if not _is_guarded(route, pattern)
        or (route in PUBLIC_ENDPOINTS | MACHINE_ENDPOINTS and not is_exact)
    )


def _routes(
    resolver: URLResolver, prefix: str = "", is_exact: bool = True
) -> Iterator[tuple[str, URLPattern, bool]]:
    """Every address, its view and whether it is exact.

    A regular expression may read like a public address and still answer at many others.
    """
    for entry in resolver.url_patterns:
        route = f"{prefix}{entry.pattern}"
        entry_is_exact = is_exact and isinstance(entry.pattern, RoutePattern)
        if isinstance(entry, URLResolver):
            yield from _routes(entry, route, entry_is_exact)
        else:
            yield route, entry, entry_is_exact


def _is_guarded(route: str, pattern: URLPattern) -> bool:
    view_class = getattr(pattern.callback, "cls", None)
    if view_class is None or not _is_undecorated(pattern.callback):
        # why: a plain Django view bypasses DRF, so the default refusal does not protect it.
        return False
    options = getattr(pattern.callback, "initkwargs", {})
    permissions = options.get("permission_classes", view_class.permission_classes)
    authentication = options.get("authentication_classes", view_class.authentication_classes)
    if not _keeps_access_methods(view_class, options):
        return False
    if route in MACHINE_ENDPOINTS:
        return tuple(permissions) == (MachineOnly,) and _asks_for_a_token(authentication)
    if LoggedIn in permissions and route not in OWN_ACCOUNT_ENDPOINTS:
        return False
    if RequirePermission in permissions and not _names_a_permission(view_class, options):
        return False
    return (
        bool(permissions)
        and authentication == APIView.authentication_classes
        and all(permission in APPROVED_PERMISSIONS for permission in permissions)
    )


def _keeps_access_methods(view_class: type[APIView], options: dict[str, Any]) -> bool:
    return not set(ACCESS_METHODS) & set(options) and all(
        getattr(view_class, name) is getattr(APIView, name) for name in ACCESS_METHODS
    )


def _asks_for_a_token(authentication: Any) -> bool:
    """One way in, and it may decide only whose token it is, not what counts as a token."""
    return len(authentication) == 1 and all(
        issubclass(way, MachineToken)
        and way.authenticate is MachineToken.authenticate
        and way.authenticate_header is MachineToken.authenticate_header
        for way in authentication
    )


def _names_a_permission(view_class: type[APIView], options: dict[str, Any]) -> bool:
    code = options.get("required_permission", getattr(view_class, "required_permission", None))
    return isinstance(code, str) and code in registry and not _hides_module(view_class, code)


def _hides_module(view_class: type[APIView], code: str) -> bool:
    """A view kept outside the app whose right it needs; turning the module off would miss it."""
    is_in_an_app = view_class.__module__.startswith("apps.")
    return not is_in_an_app and code.split(".", maxsplit=1)[0] in {
        module.code for module in modules
    }


def _is_undecorated(callback: Any) -> bool:
    """Whether the address leads straight to a DRF view.

    A decorator made with `wraps` copies the attributes of the view and may answer instead of it.
    """
    return _code_of(callback) == _code_of(APIView.as_view())


def _code_of(callback: Any) -> list[Any]:
    layers = []
    while callback is not None:
        layers.append(getattr(callback, "__code__", None))
        callback = getattr(callback, "__wrapped__", None)
    return layers
