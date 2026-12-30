from django.apps import AppConfig


class BridgeConfig(AppConfig):
    name = "apps.bridge"
    label = "bridge"
    verbose_name = "Program w firmie"

    def ready(self) -> None:
        from apps.bridge.api.problems import register_problems  # noqa: PLC0415 why: as above
        from apps.bridge.application.events import EVENTS  # noqa: PLC0415 why: Django convention
        from apps.bridge.permissions import DELIVER, MANAGE, MODULE  # noqa: PLC0415 why: as above
        from core.events.registry import event_types  # noqa: PLC0415 why: as above
        from core.modules.registry import modules  # noqa: PLC0415 why: as above
        from core.permissions.registry import registry  # noqa: PLC0415 why: as above

        modules.register(MODULE)
        registry.register(MANAGE)
        registry.register(DELIVER)
        for event_type in EVENTS:
            event_types.register(event_type)
        register_problems()
