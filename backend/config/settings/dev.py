"""Local development: services from infra/compose.dev.yml, insecure defaults."""

import structlog

from config.logging import logging_config

from .base import *

# Optional local overrides (see .env.example); real environment variables win.
env.read_env(BASE_DIR / ".env")

DEBUG = True
SECRET_KEY = env("DJANGO_SECRET_KEY", default="dev-only-insecure-key")
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]

DATABASES = {"default": env.db("DATABASE_URL", default=LOCAL_DATABASE_URL)}
# why: tests in the browser run on a port of their own, one for every worktree.
PANEL_ORIGIN = env("PANEL_ORIGIN", default=PANEL_ORIGIN)
CSRF_TRUSTED_ORIGINS = [PANEL_ORIGIN]
CELERY_BROKER_URL = env("CELERY_BROKER_URL", default="redis://127.0.0.1:6381/0")

LOGGING = logging_config(structlog.dev.ConsoleRenderer())
