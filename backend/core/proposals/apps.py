from django.apps import AppConfig


class CoreProposalsConfig(AppConfig):
    name = "core.proposals"
    label = "core_proposals"
    verbose_name = "Propozycje"

    def ready(self) -> None:
        from core.events.registry import event_types  # noqa: PLC0415 why: Django convention
        from core.permissions.application.records import (  # noqa: PLC0415 why: as above
            record_rules,
        )
        from core.permissions.registry import registry  # noqa: PLC0415 why: as above
        from core.proposals.application.events import EVENTS  # noqa: PLC0415 why: as above
        from core.proposals.models import Proposal  # noqa: PLC0415 why: as above
        from core.proposals.permissions import USE, proposals_of  # noqa: PLC0415 why: as above

        registry.register(USE)
        record_rules.register(Proposal, proposals_of)
        for event_type in EVENTS:
            event_types.register(event_type)
