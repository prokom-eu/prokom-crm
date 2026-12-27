from django.apps import AppConfig


class CorePermissionsConfig(AppConfig):
    name = "core.permissions"
    label = "core_permissions"
    verbose_name = "Uprawnienia"

    def ready(self) -> None:
        from core.events.registry import event_types  # noqa: PLC0415 why: as below
        from core.permissions.api.problems import register_problems  # noqa: PLC0415 why: as below
        from core.permissions.application.switches import ACCESS_CHANGED  # noqa: PLC0415 why: as below
        from core.permissions.registry import register_core_permissions  # noqa: PLC0415 why: Django convention

        register_core_permissions()
        event_types.register(ACCESS_CHANGED)
        register_problems()
