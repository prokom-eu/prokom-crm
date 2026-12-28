"""The only place that knows which adapter stands behind a port (docs/03 §9)."""

from typing import TYPE_CHECKING, cast

from django.conf import settings
from django.utils.module_loading import import_string

if TYPE_CHECKING:
    # why: `application` imports this module, so a real import would be a cycle.
    from core.auth.application.ports import BreachedPasswords
    from core.files.application.ports import FileStorage


def file_storage() -> FileStorage:
    return cast("FileStorage", import_string(settings.FILE_STORAGE_ADAPTER)())


def breached_passwords() -> BreachedPasswords:
    return cast("BreachedPasswords", import_string(settings.BREACH_CHECK_ADAPTER)())
