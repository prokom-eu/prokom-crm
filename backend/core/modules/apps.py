from django.apps import AppConfig


class CoreModulesConfig(AppConfig):
    name = "core.modules"
    label = "core_modules"
    verbose_name = "Moduły"

    def ready(self) -> None:
        from core.events.registry import event_types  # noqa: PLC0415 why: Django convention
        from core.modules.application.events import MODULE_SWITCHED  # noqa: PLC0415 why: as above
        from core.modules.permissions import MANAGE  # noqa: PLC0415 why: as above
        from core.permissions.registry import registry  # noqa: PLC0415 why: as above

        registry.register(MANAGE)
        event_types.register(MODULE_SWITCHED)
