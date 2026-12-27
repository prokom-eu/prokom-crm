"""System check: nothing is open to anonymous users except the public list (docs/21 §3)."""

from collections.abc import Iterator
from typing import Any

from django.core.checks import CheckMessage, Error, Tags, register
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework.views import APIView

from core.api.permissions import DenyUnlessPublic
from core.api.public_endpoints import PUBLIC_ENDPOINTS

# why: a list of allowed classes, because the ways to write an open permission cannot be counted
# (AllowAny | X, a subclass, a class with only has_object_permission).
APPROVED_PERMISSIONS = (DenyUnlessPublic,)
# A view that replaces one of these methods decides about access outside `permission_classes`.
ACCESS_METHODS = ("get_permissions", "check_permissions", "initial")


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
    """Addresses without approved access control that are missing from the public list."""
    return sorted(
        route
        for route, pattern in _routes(resolver)
        if route not in PUBLIC_ENDPOINTS and not _is_guarded(pattern)
    )


def _routes(resolver: URLResolver, prefix: str = "") -> Iterator[tuple[str, URLPattern]]:
    for entry in resolver.url_patterns:
        route = f"{prefix}{entry.pattern}"
        if isinstance(entry, URLResolver):
            yield from _routes(entry, route)
        else:
            yield route, entry


def _is_guarded(pattern: URLPattern) -> bool:
    view_class = getattr(pattern.callback, "cls", None)
    if view_class is None:
        # why: a plain Django view bypasses DRF, so the default refusal does not protect it.
        return False
    options = getattr(pattern.callback, "initkwargs", {})
    permissions = options.get("permission_classes", view_class.permission_classes)
    return (
        bool(permissions)
        and all(permission in APPROVED_PERMISSIONS for permission in permissions)
        and all(getattr(view_class, name) is getattr(APIView, name) for name in ACCESS_METHODS)
    )
