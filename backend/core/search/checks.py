"""System check: whatever can be searched is fully described, or its rights could not be checked."""

from typing import Any

from django.core.checks import CheckMessage, Error, Tags, register

from core.modules.application.declared import undeclared
from core.search.registry import search_sources


@register(Tags.security)
def sources_are_complete(**_kwargs: Any) -> list[CheckMessage]:
    return [
        Error(f"Wyszukiwanie „{source.kind}”: nieznane {missing}.", id="core_search.E001")
        for source in search_sources
        for missing in undeclared(source.model, module=source.module, permissions=(source.view,))
    ]
