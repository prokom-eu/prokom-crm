from django.apps import AppConfig


class CoreSettingsConfig(AppConfig):
    name = "core.settings"
    label = "core_settings"
    verbose_name = "Ustawienia firmy"

    def ready(self) -> None:
        from core.events.registry import event_types  # noqa: PLC0415 why: Django convention
        from core.permissions.registry import registry  # noqa: PLC0415 why: as above
        from core.settings.application.company import WORKING_HOURS  # noqa: PLC0415 why: as above
        from core.settings.application.events import SETTING_CHANGED  # noqa: PLC0415 why: as above
        from core.settings.permissions import MANAGE  # noqa: PLC0415 why: as above
        from core.settings.registry import settings_registry  # noqa: PLC0415 why: as above

        registry.register(MANAGE)
        event_types.register(SETTING_CHANGED)
        settings_registry.register(WORKING_HOURS)
