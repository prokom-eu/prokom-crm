from django.apps import AppConfig


class CaptureConfig(AppConfig):
    name = "apps.capture"
    label = "capture"
    verbose_name = "Szybki zapis"

    def ready(self) -> None:
        # why: Django convention, everything below needs the models to be loaded.
        from apps.capture import permissions as rights  # noqa: PLC0415 why: as above
        from apps.capture.api.problems import register_problems  # noqa: PLC0415 why: as above
        from apps.capture.application.events import EVENTS  # noqa: PLC0415 why: as above
        from apps.capture.application.search import SOURCE  # noqa: PLC0415 why: as above
        from apps.capture.models import Draft  # noqa: PLC0415 why: as above
        from core.events.registry import event_types  # noqa: PLC0415 why: as above
        from core.files.registry import file_owners  # noqa: PLC0415 why: as above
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
        record_rules.register(Draft, rights.drafts_of)
        file_owners.register(rights.FILES)
        register_problems()
        search_sources.register(SOURCE)
