"""Requests under the real production settings, without starting a second process."""

import importlib
import sys
from collections.abc import Iterator
from types import ModuleType

import pytest
from django.test import Client, override_settings

PROD_ENVIRONMENT = {
    "DJANGO_SECRET_KEY": "only-for-this-test-" * 4,  # pragma: allowlist secret
    "DJANGO_ALLOWED_HOSTS": "system.example.test",
    "DJANGO_CSRF_TRUSTED_ORIGINS": "https://system.example.test",
    "DATABASE_URL": "postgres://user@127.0.0.1:5432/none",
    "CELERY_BROKER_URL": "redis://127.0.0.1:6379/0",
    "FILES_ROOT": "/var/lib/prokom-crm/files",
}
# why: the database and Celery stay as in tests; everything that shapes a response is production's.
NOT_OVERRIDDEN = {"DATABASES", "CELERY_BROKER_URL"}


@pytest.fixture
def prod(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    for name, value in PROD_ENVIRONMENT.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delitem(sys.modules, "config.settings.prod", raising=False)
    return importlib.import_module("config.settings.prod")


@pytest.fixture
def prod_client(prod: ModuleType) -> Iterator[Client]:
    values = {
        name: getattr(prod, name)
        for name in dir(prod)
        if name.isupper() and name not in NOT_OVERRIDDEN
    }
    with override_settings(**values):
        yield Client(headers={"host": "system.example.test"})
