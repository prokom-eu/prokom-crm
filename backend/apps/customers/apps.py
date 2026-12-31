from django.apps import AppConfig


class CustomersConfig(AppConfig):
    name = "apps.customers"
    label = "customers"
    verbose_name = "Klienci"

    def ready(self) -> None:
        # why: Django convention, everything below needs the models to be loaded.
        from apps.customers import permissions as rights  # noqa: PLC0415 why: as above
        from apps.customers.api.problems import (  # noqa: PLC0415 why: as above
            register_problems,
        )
        from apps.customers.application.events import EVENTS  # noqa: PLC0415 why: as above
        from apps.customers.application.naming import (  # noqa: PLC0415 why: as above
            CALL,
            NAMES,
            number_of,
        )
        from apps.customers.application.search import SOURCE  # noqa: PLC0415 why: as above
        from core.command.registry import bar_commands  # noqa: PLC0415 why: as above
        from core.events.registry import event_types  # noqa: PLC0415 why: as above
        from core.modules.registry import modules  # noqa: PLC0415 why: as above
        from core.permissions.application.records import (  # noqa: PLC0415 why: as above
            record_rules,
        )
        from core.permissions.registry import registry  # noqa: PLC0415 why: as above
        from core.search.registry import search_sources  # noqa: PLC0415 why: as above

        modules.register(rights.MODULE)
        for permission in rights.PERMISSIONS:
            registry.register(permission)
        for event_type in EVENTS:
            event_types.register(event_type)
        for model, rule in rights.RECORD_RULES:
            record_rules.register(model, rule)
        register_problems()
        search_sources.register(SOURCE)
        bar_commands.register(CALL)
        bar_commands.customers = NAMES
        bar_commands.number_of = number_of
