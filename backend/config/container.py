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


def pdf_renderer() -> object:
    # why `object`: as below.
    return cast("object", import_string(settings.PDF_RENDERER_ADAPTER)())


def mailer() -> object | None:
    """None: nobody has set a mailbox, so people copy the text to their own (docs/16, K7)."""
    # why `object`: as above.
    path: str = settings.MAILER_ADAPTER
    return cast("object", import_string(path)()) if path else None


def ai_model() -> object | None:
    """None: AI is off, and the rest of the system works without it (docs/10 §3)."""
    # why: `object`, because the core uses this module too and may not import a port of an app.
    path: str = settings.AI_MODEL_ADAPTER
    return cast("object", import_string(path)()) if path else None
