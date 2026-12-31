"""Records of other apps in one shape, so the screen lays them out in one way."""

from collections.abc import Iterator

from apps.capture.application.day import WaitingDraft
from apps.cases.application.day import CaseOfDay, DayCases
from apps.cases.application.work import NamedCase
from apps.tasks.application.dto import DayWork, PromiseRow, TaskRow
from apps.today.application.dto import CaseOfItem, DoneItem, ItemKind, Progress, Thing


def of_case(case: CaseOfDay) -> Thing:
    return Thing(
        kind=ItemKind.CASE,
        id=case.id,
        title=case.title,
        step=case.next_step,
        person_id=case.owner_id,
        person_name=case.owner_name,
        customer=case.customer,
        has_hidden_customer=case.has_hidden_customer,
        case=CaseOfItem(id=case.id, number=case.number, title=case.title),
        progress=Progress(
            version=case.version,
            line=case.line,
            kind=case.kind,
            stage_id=case.stage_id,
            is_answered=case.answered_at is not None,
        ),
    )


def of_task(task: TaskRow) -> Thing:
    return Thing(
        kind=ItemKind.TASK,
        id=task.id,
        title=task.title,
        person_id=task.assignee_id,
        person_name=task.assignee_name,
        customer=task.customer,
        has_hidden_customer=task.has_hidden_customer,
        case=_case_of(task.case),
    )


def of_promise(promise: PromiseRow) -> Thing:
    return Thing(
        kind=ItemKind.PROMISE,
        id=promise.id,
        title=promise.text,
        person_id=promise.promised_by,
        person_name=promise.promised_by_name,
        customer=promise.customer,
        contact_id=promise.contact_id,
        has_hidden_customer=promise.has_hidden_customer,
        case=_case_of(promise.case),
    )


def of_draft(draft: WaitingDraft) -> Thing:
    return Thing(
        kind=ItemKind.DRAFT,
        id=draft.id,
        title=draft.text or draft.phone,
        person_id=draft.holder_id,
        person_name=draft.holder_name,
        phone=draft.phone,
    )


def _case_of(case: NamedCase | None) -> CaseOfItem | None:
    return CaseOfItem(id=case.id, number=case.number, title=case.title) if case else None


def done_today(cases: DayCases, work: DayWork) -> Iterator[DoneItem]:
    for case in cases.closed:
        yield DoneItem(kind=ItemKind.CASE, id=case.id, title=case.title, case_id=case.id)
    for task in work.done:
        about = task.case.id if task.case else None
        yield DoneItem(kind=ItemKind.TASK, id=task.id, title=task.title, case_id=about)
    for word in work.kept:
        about = word.case.id if word.case else None
        yield DoneItem(kind=ItemKind.PROMISE, id=word.id, title=word.text, case_id=about)
