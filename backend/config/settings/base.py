"""Settings shared by every environment. Environment files add secrets, hosts and the database."""

from datetime import timedelta
from pathlib import Path

import environ
import structlog
from celery.schedules import crontab

from config.logging import configure_structlog, logging_config

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()

# Ordinary account of the application. Migrations run on another one, the owner of the tables, and
# give this one its rights (core/database_account.py).
DATABASE_APP_ROLE = "prokom_app"

# Match infra/compose.dev.yml; the defaults for dev and test settings only.
LOCAL_DATABASE = "127.0.0.1:5441/prokom"
LOCAL_DATABASE_URL = (
    f"postgres://prokom_app:prokom_app@{LOCAL_DATABASE}"  # pragma: allowlist secret
)
LOCAL_OWNER_DATABASE_URL = f"postgres://prokom:prokom@{LOCAL_DATABASE}"  # pragma: allowlist secret

INSTALLED_APPS = [
    # why: `django.contrib.auth` gives password hashing and sessions tied to an account. Its groups
    # and permissions stay unused: rights live in core/permissions.
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.sessions",
    "django_linear_migrations",
    "rest_framework",
    "drf_spectacular",
    "core",
    "core.auth",
    "core.events",
    "core.actions",
    "core.permissions",
    "core.modules",
    "core.settings",
    "core.notifications",
    "core.preferences",
    "core.files",
    "core.feedback",
    "core.command",
    "core.search",
    # why: the first one, because the menu lists screens in the order of the apps.
    "apps.today",
    "core.proposals",
    "apps.bridge",
    "apps.customers",
    "apps.catalog",
    "apps.cases",
    "apps.tasks",
    "apps.capture",
    "apps.offers",
    "apps.ai_gateway",
]

MIDDLEWARE = [
    # why: outermost, so redirects and error pages carry the headers too.
    "core.api.middleware.ApiSecurityHeadersMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

LANGUAGE_CODE = "pl"
TIME_ZONE = "Europe/Warsaw"
USE_I18N = True
USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "core_auth.StaffUser"
AUTHENTICATION_BACKENDS = ["core.auth.api.sessions.StaffBackend"]
PASSWORD_HASHERS = ["django.contrib.auth.hashers.Argon2PasswordHasher"]
_VALIDATORS = "django.contrib.auth.password_validation"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"{_VALIDATORS}.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {
        "NAME": f"{_VALIDATORS}.UserAttributeSimilarityValidator",
        "OPTIONS": {"user_attributes": ("email", "full_name")},
    },
    {"NAME": f"{_VALIDATORS}.CommonPasswordValidator"},
]
# Adapter of the port `core.auth.application.ports.BreachedPasswords`.
BREACH_CHECK_ADAPTER = "core.auth.infrastructure.pwned_passwords.PwnedPasswords"

# Adapter of the port `core.files.application.ports.FileStorage` and its folder. The default is
# outside the repository; on the server FILES_ROOT names a volume that is in the backup.
FILE_STORAGE_ADAPTER = "core.files.infrastructure.local_storage.LocalStorage"
FILES_ROOT = env("FILES_ROOT", default=str(Path.home() / ".prokom-crm" / "files"))
# why: the first one refuses a body that is too large before the others keep any of it.
FILE_UPLOAD_HANDLERS = [
    "core.files.api.upload_limit.LimitedUploadHandler",
    "django.core.files.uploadhandler.MemoryFileUploadHandler",
    "django.core.files.uploadhandler.TemporaryFileUploadHandler",
]

# Adapter of the port `apps.offers.application.ports.PdfRenderer` (ADR 0018).
PDF_RENDERER_ADAPTER = "apps.offers.infrastructure.weasyprint_pdf.WeasyPrintPdf"

# Adapter of the port `apps.offers.application.ports.Mailer`. Empty: nobody has set a mailbox, so
# nothing goes out by itself (docs/16, K7).
MAILER_ADAPTER = ""

# Adapter of the port `apps.ai_gateway.application.ports.AiModel`. Empty: AI is off, and nothing
# leaves the company (docs/10 §3).
AI_MODEL_ADAPTER = env("AI_MODEL_ADAPTER", default="")

# Cookies of the panel (docs/05 §1). Production adds Secure and the __Host- prefix.
# Only for somebody who has not logged in yet. How long a logged-in person may do nothing says
# `core/auth/application/session_time.py`; the other limits are in `core/auth/api/sessions.py`.
SESSION_COOKIE_AGE = int(timedelta(hours=2).total_seconds())
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

# Address of the panel. Passkeys work only on this page and are tied to its host name.
PANEL_ORIGIN = "http://localhost:3000"
# why: the panel passes requests on to the API, so the browser names the panel as their origin.
CSRF_TRUSTED_ORIGINS = [PANEL_ORIGIN]
# Header with the address of the client, set by our own Nginx; None: the connection tells it.
CLIENT_ADDRESS_HEADER: str | None = None

configure_structlog()
LOGGING = logging_config(structlog.processors.JSONRenderer())

# why: the default is UTC, and "in the morning" means the morning of the company.
CELERY_TIMEZONE = TIME_ZONE
CELERY_BEAT_SCHEDULE = {
    # Deliveries start right after a change; this catches the failed and the forgotten ones.
    "deliver-events": {
        "task": "core.events.deliver",
        "schedule": timedelta(minutes=1),
        # why: when no worker runs, the queue would fill up with the same request.
        "options": {"expires": 60},
    },
    "watch-answers": {
        "task": "cases.watch_answers",
        "schedule": timedelta(minutes=5),
        "options": {"expires": 300},
    },
    "remind-about-drafts": {
        "task": "capture.remind_about_drafts",
        "schedule": timedelta(minutes=5),
        "options": {"expires": 300},
    },
    "remind-about-offers": {
        "task": "offers.remind",
        "schedule": timedelta(minutes=1),
        "options": {"expires": 60},
    },
    # Each offer is told about once; the later hours are for a server that was off in the morning.
    "watch-offer-validity": {
        "task": "offers.watch_validity",
        "schedule": crontab(hour="7-17", minute="0"),
        "options": {"expires": 3600},
    },
}
# why: the default one keeps a file with the times of the last runs, and nothing here needs it.
CELERY_BEAT_SCHEDULER = "celery.beat:Scheduler"

REST_FRAMEWORK = {
    # Default deny (docs/21 §3): open endpoints are listed in core/api/public_endpoints.py.
    "DEFAULT_PERMISSION_CLASSES": ["core.api.permissions.DenyUnlessPublic"],
    "DEFAULT_AUTHENTICATION_CLASSES": ["core.auth.api.authentication.StaffSessionAuthentication"],
    # why: "nobody" is None; an object that pretends to be a person is easy to let in by mistake.
    "UNAUTHENTICATED_USER": None,
    "EXCEPTION_HANDLER": "core.api.problems.exception_handler",
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["core.api.parsers.SafeJSONParser"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "PRO-KOM System API",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    # The next word of the address names the group, for people and for programs.
    "SCHEMA_PATH_PREFIX": r"/api/(bridge/|public/)?v1",
    # Fields of one name, like "kind", would get types with numbers in their names.
    "ENUM_NAME_OVERRIDES": {
        "AddressKind": "apps.customers.domain.cards.AddressKind",
        "BusinessLine": "core.domain.lines.BusinessLine",
        "CaseLayout": "apps.cases.domain.screen.CaseLayout",
        "CaseWhose": "apps.cases.domain.screen.CaseWhose",
        "CaseKind": "apps.cases.domain.progress.CaseKind",
        "CaseSource": "apps.cases.domain.progress.CaseSource",
        "CaseState": "apps.cases.domain.progress.CaseState",
        "GateRule": "apps.cases.domain.progress.GateRule",
        "OfferApprovalChange": "apps.offers.domain.approval.Change",
        "OfferApprovalDecision": "apps.offers.domain.approval.Decision",
        "OfferDecisionStep": "apps.offers.domain.countdown.Step",
        "OfferBasis": "apps.offers.domain.pricing.Basis",
        "OfferBlock": "apps.offers.domain.content.Block",
        "OfferKind": "apps.offers.domain.states.OfferKind",
        "OfferLayout": "apps.offers.domain.content.Layout",
        "OfferLineKind": "apps.offers.domain.content.LineKind",
        "OfferLineWarning": "apps.offers.domain.pricing.LineWarning",
        "OfferWithoutReason": "apps.offers.domain.approval.WithoutReason",
        "OfferMailFailure": "apps.offers.domain.mailing.WhyNotMailed",
        "OfferPart": "apps.offers.domain.team.Part",
        "OfferBrand": "apps.offers.application.page.Brand",
        "OfferState": "apps.offers.domain.states.OfferState",
        "Origin": "apps.tasks.domain.kinds.Origin",
        "Outcome": "apps.cases.domain.progress.Outcome",
        "ConsentSource": "apps.customers.domain.cards.ConsentSource",
        "CustomerKind": "apps.customers.domain.cards.CustomerKind",
        "CustomerSource": "apps.customers.domain.cards.CustomerSource",
        "CustomerState": "apps.customers.domain.cards.CustomerState",
        "PriceSource": "apps.catalog.domain.kinds.PriceSource",
        "DraftMissing": "apps.capture.domain.draft.Missing",
        "DayItemKind": "apps.today.application.dto.ItemKind",
    },
}
