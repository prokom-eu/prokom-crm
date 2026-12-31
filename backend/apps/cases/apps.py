from django.apps import AppConfig


class CasesConfig(AppConfig):
    name = "apps.cases"
    label = "cases"
    verbose_name = "Sprawy"

    def ready(self) -> None:
        # why: Django convention, everything below needs the models to be loaded.
        from apps.cases import permissions as rights  # noqa: PLC0415 why: as above
        from apps.cases.api.problems import register_problems  # noqa: PLC0415 why: as above
        from apps.cases.application.answer_time import (  # noqa: PLC0415 why: as above
            ANSWER_MINUTES,
        )
        from apps.cases.application.events import EVENTS  # noqa: PLC0415 why: as above
        from apps.cases.application.search import SOURCE  # noqa: PLC0415 why: as above
        from core.events.registry import event_types  # noqa: PLC0415 why: as above
        from core.modules.registry import modules  # noqa: PLC0415 why: as above
        from core.permissions.application.records import (  # noqa: PLC0415 why: as above
            record_rules,
        )
        from core.permissions.registry import registry  # noqa: PLC0415 why: as above
        from core.search.registry import search_sources  # noqa: PLC0415 why: as above
        from core.settings.registry import settings_registry  # noqa: PLC0415 why: as above

        modules.register(rights.MODULE)
        for permission in rights.PERMISSIONS:
            registry.register(permission)
        for event_type in EVENTS:
            event_types.register(event_type)
        for model, rule in rights.RECORD_RULES:
            record_rules.register(model, rule)
        for setting in ANSWER_MINUTES.values():
            settings_registry.register(setting)
        register_problems()
        search_sources.register(SOURCE)
