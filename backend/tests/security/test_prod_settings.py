"""Production settings seen from outside: headers, cookies, no debug mode (docs/21 §2, step 0.1)."""

import importlib
import sys
from types import ModuleType

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.http import HttpRequest, HttpResponse
from django.middleware.csrf import get_token
from django.test import Client, override_settings
from django.urls import path

HEALTH = "/api/v1/health"


def form(request: HttpRequest) -> HttpResponse:
    return HttpResponse(get_token(request))


def crash(_request: HttpRequest) -> HttpResponse:
    raise RuntimeError("secret detail")  # noqa: TRY003 why: the message must not leak


urlpatterns = [path("form", form), path("crash", crash)]


def test_response_carries_every_security_header(prod_client: Client) -> None:
    response = prod_client.get(HEALTH, secure=True)

    assert response.headers["Strict-Transport-Security"] == "max-age=31536000; includeSubDomains"
    assert response.headers["Content-Security-Policy"] == (
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    )
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "same-origin"
    assert response.headers["Cross-Origin-Opener-Policy"] == "same-origin"
    assert response.headers["Cache-Control"] == "no-store"


def test_error_page_carries_the_content_security_policy_too(prod_client: Client) -> None:
    response = prod_client.get("/no-such-page", secure=True)

    assert response.status_code == 404
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]


def test_plain_http_is_redirected_to_https(prod_client: Client) -> None:
    response = prod_client.get("/anything")

    assert response.status_code == 301
    assert response.headers["Location"].startswith("https://")


def test_foreign_host_header_is_rejected(prod_client: Client) -> None:
    response = prod_client.get(HEALTH, secure=True, headers={"host": "attacker.example"})

    assert response.status_code == 400


def test_csrf_cookie_travels_only_over_https_and_only_to_this_host(prod_client: Client) -> None:
    with override_settings(ROOT_URLCONF=__name__):
        response = prod_client.get("/form", secure=True)

    cookie = response.cookies["__Host-csrftoken"]
    assert cookie["secure"] is True
    assert cookie["samesite"] == "Lax"
    assert cookie["path"] == "/"
    assert not cookie["domain"]


def test_session_cookie_is_unreadable_for_scripts_and_bound_to_https(prod: ModuleType) -> None:
    assert prod.SESSION_COOKIE_NAME == "__Host-sessionid"
    assert prod.SESSION_COOKIE_SECURE is True
    assert prod.SESSION_COOKIE_HTTPONLY is True
    assert prod.SESSION_COOKIE_SAMESITE == "Lax"


def test_crash_does_not_reveal_details(prod_client: Client) -> None:
    prod_client.raise_request_exception = False

    with override_settings(ROOT_URLCONF=__name__):
        response = prod_client.get("/crash", secure=True)

    assert response.status_code == 500
    assert b"secret detail" not in response.content
    assert b"Traceback" not in response.content


def test_old_secret_keys_are_read_only_when_somebody_gives_them(
    prod: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert prod.SECRET_KEY_FALLBACKS == []

    monkeypatch.setenv("DJANGO_SECRET_KEY_FALLBACKS", "old-one,older-one")
    monkeypatch.delitem(sys.modules, prod.__name__)

    again = importlib.import_module("config.settings.prod")
    assert again.SECRET_KEY_FALLBACKS == ["old-one", "older-one"]


def test_passkeys_work_only_on_the_panel(prod: ModuleType) -> None:
    assert prod.PANEL_ORIGIN == "https://system.example.test"


def test_attempts_are_counted_for_the_client_and_not_for_nginx(prod: ModuleType) -> None:
    assert prod.CLIENT_ADDRESS_HEADER == "HTTP_X_REAL_IP"


def test_debug_and_django_admin_are_off(prod: ModuleType) -> None:
    assert prod.DEBUG is False
    assert "django.contrib.admin" not in prod.INSTALLED_APPS


@pytest.mark.parametrize("hosts", ["*", "system.example.test,*", ".example.test"])
def test_production_refuses_a_wildcard_host(
    prod: ModuleType, monkeypatch: pytest.MonkeyPatch, hosts: str
) -> None:
    monkeypatch.setenv("DJANGO_ALLOWED_HOSTS", hosts)
    monkeypatch.delitem(sys.modules, prod.__name__)

    with pytest.raises(ImproperlyConfigured, match="DJANGO_ALLOWED_HOSTS"):
        importlib.import_module("config.settings.prod")


@pytest.mark.parametrize("folder", ["", "files", "./files"])
def test_production_needs_a_full_path_to_the_files(
    prod: ModuleType, monkeypatch: pytest.MonkeyPatch, folder: str
) -> None:
    """Any other one depends on the folder in which the server was started."""
    monkeypatch.setenv("FILES_ROOT", folder)
    monkeypatch.delitem(sys.modules, prod.__name__)

    with pytest.raises(ImproperlyConfigured, match="FILES_ROOT"):
        importlib.import_module("config.settings.prod")


@pytest.mark.parametrize(
    "name",
    [
        "DJANGO_SECRET_KEY",
        "DJANGO_ALLOWED_HOSTS",
        "DJANGO_CSRF_TRUSTED_ORIGINS",
        "DATABASE_URL",
        "CELERY_BROKER_URL",
        "FILES_ROOT",
    ],
)
def test_production_does_not_start_without_a_required_variable(
    prod: ModuleType, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    monkeypatch.delenv(name)
    monkeypatch.delitem(sys.modules, prod.__name__)

    with pytest.raises(ImproperlyConfigured, match=name):
        importlib.import_module("config.settings.prod")
