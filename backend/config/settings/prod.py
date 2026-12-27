"""Production: every secret and host comes from the environment, nothing has a default."""

from datetime import timedelta

from django.core.exceptions import ImproperlyConfigured

from .base import *

DEBUG = False
SECRET_KEY = env("DJANGO_SECRET_KEY")
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS")
if any(host.strip().startswith(("*", ".")) for host in ALLOWED_HOSTS):
    # why: a forged Host header would end up in links that the system sends out.
    raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS: full host names only")  # noqa: TRY003 why: one use
CSRF_TRUSTED_ORIGINS = env.list("DJANGO_CSRF_TRUSTED_ORIGINS")

DATABASES = {"default": env.db("DATABASE_URL")}
CELERY_BROKER_URL = env("CELERY_BROKER_URL")

SECURE_SSL_REDIRECT = True
# why: the container health probe calls plain HTTP from inside the server.
SECURE_REDIRECT_EXEMPT = [r"^api/v1/health$"]
# why: safe only behind our Nginx, which always overwrites this header (docs/20).
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_HSTS_SECONDS = int(timedelta(days=365).total_seconds())
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
# why: W021 asks for HSTS preload, which works only for a whole domain; the CRM is a subdomain.
SILENCED_SYSTEM_CHECKS = ["security.W021"]

# why: browsers accept a __Host- cookie only over HTTPS, for "/" and without Domain, so no other
# page of the company's domain can plant or read it.
SESSION_COOKIE_NAME = "__Host-sessionid"
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_NAME = "__Host-csrftoken"
CSRF_COOKIE_SECURE = True
