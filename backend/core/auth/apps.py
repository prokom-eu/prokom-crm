from django.apps import AppConfig


class CoreAuthConfig(AppConfig):
    name = "core.auth"
    # why: Django's own accounts application already has the label "auth".
    label = "core_auth"
    verbose_name = "Konta pracowników"

    def ready(self) -> None:
        from core.auth.api import schema  # noqa: F401, PLC0415 why: importing registers it
        from core.auth.api.problems import register_problems  # noqa: PLC0415 why: Django convention
        from core.auth.application.security_log import register_security_events  # noqa: PLC0415 why: as above
        from core.auth.application.session_time import IDLE_MINUTES  # noqa: PLC0415 why: as above
        from core.settings.registry import settings_registry  # noqa: PLC0415 why: as above

        register_problems()
        settings_registry.register(IDLE_MINUTES)
        register_security_events()
