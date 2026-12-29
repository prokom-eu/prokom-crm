from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = "core"
    verbose_name = "Rdzeń"

    def ready(self) -> None:
        # why: importing the modules registers the system check and the description of the API.
        from core.api import checks, schema  # noqa: F401, PLC0415
