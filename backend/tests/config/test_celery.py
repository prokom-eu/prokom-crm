from celery import current_app

from config import celery_app


def test_celery_uses_django_settings() -> None:
    assert current_app.main == celery_app.main == "prokom_crm"
    assert celery_app.conf.task_always_eager is True
