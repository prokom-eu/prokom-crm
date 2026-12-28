from django.apps import AppConfig


class CoreFilesConfig(AppConfig):
    name = "core.files"
    label = "core_files"
    verbose_name = "Pliki"

    def ready(self) -> None:
        from core.events.registry import event_types  # noqa: PLC0415 why: Django convention
        from core.files import checks  # noqa: F401, PLC0415 why: importing registers the check
        from core.files.api.problems import register_problems  # noqa: PLC0415 why: as above
        from core.files.application.events import FILE_ADDED  # noqa: PLC0415 why: as above
        from core.files.permissions import USE  # noqa: PLC0415 why: as above
        from core.permissions.registry import registry  # noqa: PLC0415 why: as above

        registry.register(USE)
        event_types.register(FILE_ADDED)
        register_problems()
