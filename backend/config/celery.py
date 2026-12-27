"""Celery application: the worker entry point (`celery -A config worker`).

It does not pick a settings module: `config` is imported by WSGI/ASGI too, so a default here
would override theirs. Workers get DJANGO_SETTINGS_MODULE from the environment.
"""

from logging.config import dictConfig
from typing import Any

from celery import Celery
from celery.signals import setup_logging
from django.conf import settings

app = Celery("prokom_crm")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


@setup_logging.connect
def use_project_logging(**_kwargs: Any) -> None:
    """Without a receiver Celery installs its own log handlers, which mask no personal data."""
    dictConfig(settings.LOGGING)
