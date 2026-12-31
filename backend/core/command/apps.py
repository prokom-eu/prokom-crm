from django.apps import AppConfig


class CoreCommandConfig(AppConfig):
    name = "core.command"
    label = "core_command"
    verbose_name = "Polecenia paska"

    def ready(self) -> None:
        from core.command import checks  # noqa: F401, PLC0415 why: importing registers the check
