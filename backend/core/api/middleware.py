from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

# The API returns data, never pages: a browser has nothing to load, frame or submit here.
CONTENT_SECURITY_POLICY = (
    "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
)


class ApiSecurityHeadersMiddleware:
    """Headers Django 5.2 does not set by itself: CSP and no caching of API answers."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        response = self.get_response(request)
        response.headers.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
        response.headers.setdefault("Cache-Control", "no-store")
        return response
