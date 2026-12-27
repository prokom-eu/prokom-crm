"""Settings shared by every environment. Environment files add secrets, hosts and the database."""

from pathlib import Path

import environ
import structlog

from config.logging import configure_structlog, logging_config

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()

# Matches infra/compose.dev.yml; the default for dev and test settings only.
LOCAL_DATABASE_URL = "postgres://prokom:prokom@127.0.0.1:5441/prokom"  # pragma: allowlist secret

INSTALLED_APPS = [
    "django_linear_migrations",
    "rest_framework",
    "drf_spectacular",
    "core",
]

MIDDLEWARE = [
    # why: outermost, so redirects and error pages carry the headers too.
    "core.api.middleware.ApiSecurityHeadersMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

LANGUAGE_CODE = "pl"
TIME_ZONE = "Europe/Warsaw"
USE_I18N = True
USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Cookies of the panel (docs/05 §1). Production adds Secure and the __Host- prefix.
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

configure_structlog()
LOGGING = logging_config(structlog.processors.JSONRenderer())

REST_FRAMEWORK = {
    # Default deny (docs/21 §3): public endpoints are listed in core/api/public_endpoints.py.
    "DEFAULT_PERMISSION_CLASSES": ["core.api.permissions.DenyUnlessPublic"],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    # why: accounts arrive in step 0.3; until then DRF must not reach for django.contrib.auth.
    "UNAUTHENTICATED_USER": None,
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "PRO-KOM System API",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}
