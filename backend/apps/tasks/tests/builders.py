"""Tasks, promises and comments for tests. Everything is made up."""

from datetime import timedelta
from uuid import UUID

from apps.tasks.application.commands import add_comment, add_task, give_promise
from apps.tasks.application.dto import PromiseData, TaskData, about_case
from apps.tasks.models import Comment, Promise, Task
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW
from tests.company import as_

TOMORROW = NOW + timedelta(days=1)


def task_for(person: StaffUser, case_id: UUID | None = None, *, title: str = "Zadzwoń") -> Task:
    added: UUID = add_task(
        as_(person),
        task=TaskData(title=title, assignee_id=person.pk, due_at=TOMORROW),
        about=about_case(case_id) if case_id else None,
    )
    return Task.objects.get(pk=added)


def promise_of(person: StaffUser, case_id: UUID) -> Promise:
    given: UUID = give_promise(
        as_(person),
        promise=PromiseData(text="Oddzwonię", promised_by=person.pk, due_at=TOMORROW),
        about=about_case(case_id),
    )
    return Promise.objects.get(pk=given)


def comment_by(person: StaffUser, case_id: UUID, *mentioned: UUID) -> Comment:
    added: UUID = add_comment(
        as_(person), case_id=case_id, text="Klient woli środę", mentioned=mentioned
    )
    return Comment.objects.get(pk=added)


def work_with_everything(person: StaffUser, pk: UUID) -> None:
    """Under this identifier, so every address leads to something."""
    about = {"subject_kind": "", "line": "", "origin": "PERSON", "due_at": TOMORROW}
    Task.objects.create(
        pk=pk, title="Zadzwoń", assignee=person, created_by=person, created_at=NOW, **about
    )
    Promise.objects.create(pk=pk, text="Oddzwonię", promised_by=person, created_at=NOW, **about)
