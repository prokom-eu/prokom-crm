"""Celery application: the worker entry point (`celery -A config worker`).

It does not pick a settings module: `config` is imported by WSGI/ASGI too, so a default here
would override theirs. Workers get DJANGO_SETTINGS_MODULE from the environment.
"""

from celery import Celery

app = Celery("prokom_crm")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
