"""Production: every secret and host comes from the environment, no required one has a default."""

from datetime import timedelta
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

from .base import *

DEBUG = False
SECRET_KEY = env("DJANGO_SECRET_KEY")
# Earlier keys, only while SECRET_KEY is being replaced (docs/05 §1).
SECRET_KEY_FALLBACKS = env.list("DJANGO_SECRET_KEY_FALLBACKS", default=[])
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS")
if any(host.strip().startswith(("*", ".")) for host in ALLOWED_HOSTS):
    # why: a forged Host header would end up in links that the system sends out.
    raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS: full host names only")  # noqa: TRY003 why: one use
CSRF_TRUSTED_ORIGINS = env.list("DJANGO_CSRF_TRUSTED_ORIGINS")
# The first origin is the panel; changing it makes passkeys useless.
PANEL_ORIGIN = CSRF_TRUSTED_ORIGINS[0]

DATABASES = {"default": env.db("DATABASE_URL")}
CELERY_BROKER_URL = env("CELERY_BROKER_URL")
# why: the default folder of a container disappears with the next deployment.
FILES_ROOT = env("FILES_ROOT")
if not Path(FILES_ROOT).anchor:
    raise ImproperlyConfigured("FILES_ROOT: full path only")  # noqa: TRY003 why: one use

SECURE_SSL_REDIRECT = True
# why: the container health probe calls plain HTTP from inside the server.
SECURE_REDIRECT_EXEMPT = [r"^api/v1/health$"]
# why: safe only behind our Nginx, which always overwrites this header (docs/20).
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
# why: as above. Without it every client has the address of Nginx and shares one limit of attempts.
CLIENT_ADDRESS_HEADER = "HTTP_X_REAL_IP"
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

# The one mailbox that sends offers (docs/16, K7). Without MAIL_HOST nothing goes out by itself.
if EMAIL_HOST := env("MAIL_HOST", default=""):
    MAILER_ADAPTER = "apps.offers.infrastructure.smtp_mailer.SmtpMailer"
    EMAIL_PORT = env.int("MAIL_PORT", default=587)
    EMAIL_HOST_USER = env("MAIL_USER")
    EMAIL_HOST_PASSWORD = env("MAIL_PASSWORD")
    DEFAULT_FROM_EMAIL = env("MAIL_FROM")
    # why: with an empty name or password Django would not log in, and would not say so.
    if not (EMAIL_HOST_USER and EMAIL_HOST_PASSWORD and "@" in DEFAULT_FROM_EMAIL):
        raise ImproperlyConfigured("MAIL_USER, MAIL_PASSWORD, MAIL_FROM")  # noqa: TRY003 why: one use
    # Always encrypted: 465 from the first byte, any other port after STARTTLS.
    EMAIL_USE_SSL = EMAIL_PORT == 465  # noqa: PLR2004 why: the number is its name
    EMAIL_USE_TLS = not EMAIL_USE_SSL
    # For the answer to a mail; the adapter waits much shorter for the connection. why: a server may
    # look through the file for a while before it says that it took the mail.
    EMAIL_TIMEOUT = 120
