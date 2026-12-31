from django.apps import AppConfig


class CoreSearchConfig(AppConfig):
    name = "core.search"
    label = "core_search"
    verbose_name = "Wyszukiwanie"

    def ready(self) -> None:
        from core.permissions.registry import registry  # noqa: PLC0415 why: Django convention
        from core.search import checks  # noqa: F401, PLC0415 why: importing registers the check
        from core.search.permissions import USE  # noqa: PLC0415 why: Django convention

        registry.register(USE)
