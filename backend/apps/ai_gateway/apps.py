from django.apps import AppConfig


class AiGatewayConfig(AppConfig):
    name = "apps.ai_gateway"
    label = "ai_gateway"
    verbose_name = "Bramka AI"

    def ready(self) -> None:
        # why: Django convention, everything below needs the models to be loaded.
        from apps.ai_gateway import permissions as rights  # noqa: PLC0415 why: as above
        from apps.ai_gateway.application.budget import MONTHLY_LIMIT  # noqa: PLC0415 why: as above
        from apps.ai_gateway.application.events import EVENTS  # noqa: PLC0415 why: as above
        from apps.ai_gateway.application.new_case import NEW_CASE  # noqa: PLC0415 why: as above
        from apps.ai_gateway.models import AiCall  # noqa: PLC0415 why: as above
        from core.events.registry import event_types  # noqa: PLC0415 why: as above
        from core.modules.registry import modules  # noqa: PLC0415 why: as above
        from core.permissions.application.records import (  # noqa: PLC0415 why: as above
            record_rules,
        )
        from core.permissions.registry import registry  # noqa: PLC0415 why: as above
        from core.proposals.registry import proposables  # noqa: PLC0415 why: as above
        from core.settings.registry import settings_registry  # noqa: PLC0415 why: as above

        modules.register(rights.MODULE)
        registry.register(rights.USE)
        record_rules.register(AiCall, rights.calls_of)
        for event_type in EVENTS:
            event_types.register(event_type)
        settings_registry.register(MONTHLY_LIMIT)
        proposables.register(NEW_CASE)
