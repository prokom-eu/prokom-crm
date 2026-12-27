from django.apps import AppConfig
from django.db.models.signals import post_migrate
from django.utils.module_loading import autodiscover_modules


class CoreEventsConfig(AppConfig):
    name = "core.events"
    label = "core_events"
    verbose_name = "Dziennik zdarzeń"

    def ready(self) -> None:
        from core.database_account import grant_application_rights  # noqa: PLC0415 why: Django convention

        # why: one sender is enough; Django sends the signal when the tables of all apps are ready.
        post_migrate.connect(grant_application_rights, sender=self)
        autodiscover_modules("application.reactions")
