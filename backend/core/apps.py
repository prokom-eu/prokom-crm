from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = "core"
    verbose_name = "Rdzeń"

    def ready(self) -> None:
        # why: importing the module registers its system check.
        from core.api import checks  # noqa: F401, PLC0415
