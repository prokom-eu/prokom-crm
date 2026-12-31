from django.apps import AppConfig


class TodayConfig(AppConfig):
    """Has no tables: it puts the day together from what other apps answer."""

    name = "apps.today"
    label = "today"
    verbose_name = "Dziś"

    def ready(self) -> None:
        # why: Django convention, everything below needs the models to be loaded.
        from apps.today import permissions as rights  # noqa: PLC0415 why: as above
        from core.modules.registry import modules  # noqa: PLC0415 why: as above
        from core.permissions.registry import registry  # noqa: PLC0415 why: as above

        modules.register(rights.MODULE)
        for permission in rights.PERMISSIONS:
            registry.register(permission)
