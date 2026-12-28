"""System checks: where files lie, and whether every record that has files is fully described."""

from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.checks import CheckMessage, Error, Tags, register

from core.files.registry import file_owners
from core.modules.application.declared import undeclared


@register(Tags.security, deploy=True)
def files_are_outside_the_code(**_kwargs: Any) -> list[CheckMessage]:
    """A web server or Git could pick them up from there."""
    code = Path(settings.BASE_DIR).parent.resolve()
    if not Path(settings.FILES_ROOT).resolve().is_relative_to(code):
        return []
    return [
        Error(
            "Katalog plików (FILES_ROOT) leży w katalogu z kodem.",
            hint="Podaj pełną ścieżkę poza repozytorium, np. /var/lib/prokom-crm/files.",
            id="core_files.E001",
        )
    ]


@register(Tags.security)
def owners_are_complete(**_kwargs: Any) -> list[CheckMessage]:
    return [
        Error(f"Pliki rekordu „{owner.kind}”: nieznane {missing}.", id="core_files.E002")
        for owner in file_owners
        for missing in undeclared(
            owner.model, module=owner.module, permissions=(owner.view, owner.change)
        )
    ]
