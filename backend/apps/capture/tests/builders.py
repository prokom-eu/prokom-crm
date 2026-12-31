"""Drafts for tests. Everything is made up."""

from datetime import timedelta
from uuid import UUID

from apps.capture.application.commands import save_draft
from apps.capture.application.dto import AsCase, AsCustomer, AsTask, DraftData
from apps.capture.models import Draft
from apps.cases.application.dto import CaseData
from apps.cases.application.kinds import CaseKind
from apps.tasks.application.dto import TaskData
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW
from core.domain.ids import new_id
from core.domain.lines import BusinessLine
from tests.company import ANNA, as_, card

CAMERAS = DraftData(text="Pan z pensjonatu chce kamery, 600 000 000")
AS_CUSTOMER = AsCustomer(card=card("Willa Zmyślona"), person=ANNA)
AS_CASE = AsCase(
    line=BusinessLine.BUSINESS, kind=CaseKind.SALE, case=CaseData(title="Kamery w pensjonacie")
)


def as_task(person: StaffUser) -> AsTask:
    return AsTask(TaskData(title="Oddzwoń", assignee_id=person.pk, due_at=NOW + timedelta(days=1)))


def draft_of(person: StaffUser, draft: DraftData = CAMERAS) -> Draft:
    saved: UUID = save_draft(as_(person), draft=draft)
    return Draft.objects.get(pk=saved)


def draft_with_everything(person: StaffUser, pk: UUID) -> None:
    """Under this identifier, so every address leads to something."""
    Draft.objects.create(
        pk=pk, text="Kamery", author=person, holder=person, captured_at=NOW, saved_at=NOW
    )


def forgotten_until_now(person: StaffUser) -> Draft:
    """The time to remind about it has come."""
    draft = draft_of(person)
    Draft.objects.filter(pk=draft.pk).update(remind_at=NOW)
    return draft


def finished_as_task(person: StaffUser) -> Draft:
    draft = draft_of(person)
    Draft.objects.filter(pk=draft.pk).update(
        state="FINISHED", closed_at=NOW, closed_by=person, result_kind="task", result_id=new_id()
    )
    return draft
