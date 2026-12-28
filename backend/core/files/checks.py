"""System check: files of customers never lie where a web server or Git could pick them up."""

from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.checks import CheckMessage, Error, Tags, register


@register(Tags.security, deploy=True)
def files_are_outside_the_code(**_kwargs: Any) -> list[CheckMessage]:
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
