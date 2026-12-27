"""System check: nothing is open to anonymous users except the public list (docs/21 §3)."""

from collections.abc import Iterator
from typing import Any

from django.core.checks import CheckMessage, Error, Tags, register
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework.permissions import AllowAny

from core.api.public_endpoints import PUBLIC_ENDPOINTS


@register(Tags.security)
def public_views_are_listed(**_kwargs: Any) -> list[CheckMessage]:
    return [
        Error(
            f"Widok „{name}” jest otwarty dla każdego, a nie ma go na liście publicznych.",
            hint="Zadeklaruj uprawnienie albo dopisz nazwę w core/api/public_endpoints.py.",
            id="core.E001",
        )
        for name in undeclared_public_views(get_resolver())
    ]


def undeclared_public_views(resolver: URLResolver) -> list[str]:
    """Names of views without any access control that are missing from the public list."""
    return sorted(
        name
        for name, pattern in _patterns(resolver)
        if name not in PUBLIC_ENDPOINTS and _is_open(pattern)
    )


def _patterns(resolver: URLResolver, namespace: str = "") -> Iterator[tuple[str, URLPattern]]:
    for entry in resolver.url_patterns:
        if isinstance(entry, URLResolver):
            prefix = f"{namespace}{entry.namespace}:" if entry.namespace else namespace
            yield from _patterns(entry, prefix)
        else:
            yield f"{namespace}{entry.name or entry.pattern}", entry


def _is_open(pattern: URLPattern) -> bool:
    view_class = getattr(pattern.callback, "cls", None)
    if view_class is None:
        # why: a plain Django view bypasses DRF, so the default refusal does not protect it.
        return True
    options = getattr(pattern.callback, "initkwargs", {})
    permissions = options.get("permission_classes", view_class.permission_classes)
    return not permissions or AllowAny in permissions
