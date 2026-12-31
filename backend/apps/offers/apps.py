from django.apps import AppConfig


class OffersConfig(AppConfig):
    name = "apps.offers"
    label = "offers"
    verbose_name = "Oferty"

    def ready(self) -> None:
        # why: Django convention, everything below needs the models to be loaded.
        from apps.offers import permissions as rights  # noqa: PLC0415 why: as above
        from apps.offers.api.problems import register_problems  # noqa: PLC0415 why: as above
        from apps.offers.application.events import EVENTS  # noqa: PLC0415 why: as above
        from apps.offers.application.rules import SETTINGS  # noqa: PLC0415 why: as above
        from core.events.registry import event_types  # noqa: PLC0415 why: as above
        from core.modules.registry import modules  # noqa: PLC0415 why: as above
        from core.permissions.application.records import (  # noqa: PLC0415 why: as above
            record_rules,
        )
        from core.permissions.registry import registry  # noqa: PLC0415 why: as above
        from core.settings.registry import settings_registry  # noqa: PLC0415 why: as above

        modules.register(rights.MODULE)
        for permission in rights.PERMISSIONS:
            registry.register(permission)
        for event_type in EVENTS:
            event_types.register(event_type)
        for model, rule in rights.RECORD_RULES:
            record_rules.register(model, rule)
        for setting in SETTINGS:
            settings_registry.register(setting)
        register_problems()
