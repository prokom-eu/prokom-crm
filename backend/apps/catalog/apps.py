from django.apps import AppConfig


class CatalogConfig(AppConfig):
    name = "apps.catalog"
    label = "catalog"
    verbose_name = "Katalog i Cennik usług"

    def ready(self) -> None:
        # why: Django convention, everything below needs the models to be loaded.
        from apps.catalog import permissions as rights  # noqa: PLC0415 why: as above
        from apps.catalog.api.problems import register_problems  # noqa: PLC0415 why: as above
        from apps.catalog.application.events import EVENTS  # noqa: PLC0415 why: as above
        from core.events.registry import event_types  # noqa: PLC0415 why: as above
        from core.modules.registry import modules  # noqa: PLC0415 why: as above
        from core.permissions.registry import registry  # noqa: PLC0415 why: as above

        modules.register(rights.MODULE)
        for permission in rights.PERMISSIONS:
            registry.register(permission)
        for event_type in EVENTS:
            event_types.register(event_type)
        register_problems()
