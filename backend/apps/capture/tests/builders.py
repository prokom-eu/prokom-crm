"""Drafts for tests. Everything is made up."""

from uuid import UUID

from apps.capture.application.commands import save_draft
from apps.capture.application.dto import DraftData
from apps.capture.models import Draft
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW
from tests.company import as_

CAMERAS = DraftData(text="Pan z pensjonatu chce kamery, 600 000 000")


def draft_of(person: StaffUser, draft: DraftData = CAMERAS) -> Draft:
    saved: UUID = save_draft(as_(person), draft=draft)
    return Draft.objects.get(pk=saved)


def draft_with_everything(person: StaffUser, pk: UUID) -> None:
    """Under this identifier, so every address leads to something."""
    Draft.objects.create(
        pk=pk, text="Kamery", author=person, holder=person, captured_at=NOW, saved_at=NOW
    )
