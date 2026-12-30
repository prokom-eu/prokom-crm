from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from django.db.models import F, QuerySet

from apps.cases.application.work import NamedCase, case_for_work, named_cases
from apps.customers.application.work import NamedCustomer, named_customers
from apps.tasks.application.dto import (
    CaseWork,
    CommentPage,
    CommentRow,
    MyWork,
    PromiseRow,
    TaskRow,
)
from apps.tasks.domain.kinds import Origin
from apps.tasks.models import Comment, Promise, Task
from apps.tasks.permissions import TASKS_VIEW
from core.auth.models import StaffUser
from core.permissions.application.access import require_permission
from core.permissions.application.records import visible

PAGE = 50
# Nobody works through more at once; `has_more` tells the screen to say so.
MOST = 200


@dataclass(frozen=True, slots=True)
class _Names:
    """What the rows are about, read once for all of them."""

    cases: dict[UUID, NamedCase]
    customers: dict[UUID, NamedCustomer]

    def customer_of(self, row: Task | Promise) -> NamedCustomer | None:
        customer_id = _customer_of(row, self.cases)
        return self.customers.get(customer_id) if customer_id else None

    def hides_customer_of(self, row: Task | Promise) -> bool:
        return _customer_of(row, self.cases) is not None and self.customer_of(row) is None


def my_work(user: StaffUser, *, now: datetime) -> MyWork:
    """What this person has to do, and what they have promised and not done in time.

    The second part belongs to "Wymaga reakcji" on the screen of the day.
    """
    require_permission(user, TASKS_VIEW)
    tasks = _tasks(user, Task.objects.filter(assignee=user, done_at=None))
    late = Promise.objects.filter(promised_by=user, kept_at=None, due_at__lte=now)
    promises = _promises(user, late)
    names = _names(user, [*tasks, *promises])
    return MyWork(
        tasks=tuple(_task(one, names) for one in tasks[:MOST]),
        broken_promises=tuple(_promise(one, names) for one in promises[:MOST]),
        has_more=max(len(tasks), len(promises)) > MOST,
    )


def case_work(user: StaffUser, case_id: UUID) -> CaseWork:
    """Tasks and promises on the card of a case; what is still open comes first."""
    require_permission(user, TASKS_VIEW)
    case_for_work(user, case_id)
    tasks = _tasks(user, Task.objects.filter(case_id=case_id))
    promises = _promises(user, Promise.objects.filter(case_id=case_id))
    names = _names(user, [*tasks, *promises])
    return CaseWork(
        tasks=tuple(_task(one, names) for one in tasks[:MOST]),
        promises=tuple(_promise(one, names) for one in promises[:MOST]),
        has_more=max(len(tasks), len(promises)) > MOST,
    )


def case_comments(user: StaffUser, case_id: UUID, *, before: UUID | None = None) -> CommentPage:
    """The newest first. `before` is the oldest one that the screen already has."""
    require_permission(user, TASKS_VIEW)
    case_for_work(user, case_id)
    comments = Comment.objects.filter(case_id=case_id)
    if before:
        comments = comments.filter(pk__lt=before)
    read = visible(user, comments).select_related("author").order_by("-id")[: PAGE + 1]
    rows = [
        CommentRow(one.pk, one.author_id, one.author.full_name, one.text, one.created_at)
        for one in read
    ]
    return CommentPage(tuple(rows[:PAGE]), has_more=len(rows) > PAGE)


def _tasks(user: StaffUser, tasks: QuerySet[Task]) -> list[Task]:
    """One more than the screen gets, which says that there are more."""
    order = (F("done_at").desc(nulls_first=True), "due_at", "id")
    return list(visible(user, tasks.select_related("assignee")).order_by(*order)[: MOST + 1])


def _promises(user: StaffUser, promises: QuerySet[Promise]) -> list[Promise]:
    order = (F("kept_at").desc(nulls_first=True), "due_at", "id")
    return list(visible(user, promises.select_related("promised_by")).order_by(*order)[: MOST + 1])


def _names(user: StaffUser, rows: list[Task | Promise]) -> _Names:
    cases = named_cases(user, {one.case_id for one in rows if one.case_id})
    ids = {_customer_of(one, cases) for one in rows}
    return _Names(cases, named_customers(user, {one for one in ids if one}))


def _customer_of(row: Task | Promise, cases: dict[UUID, NamedCase]) -> UUID | None:
    # why: a case may have got another customer since the row was added.
    if row.case_id is None:
        return row.customer_id
    case = cases.get(row.case_id)
    return case.customer_id if case else None


def _task(task: Task, names: _Names) -> TaskRow:
    return TaskRow(
        id=task.pk,
        version=task.version,
        title=task.title,
        assignee_id=task.assignee_id,
        assignee_name=task.assignee.full_name,
        due_at=task.due_at,
        done_at=task.done_at,
        origin=Origin(task.origin),
        case=names.cases.get(task.case_id) if task.case_id else None,
        customer=names.customer_of(task),
        has_hidden_customer=names.hides_customer_of(task),
    )


def _promise(promise: Promise, names: _Names) -> PromiseRow:
    return PromiseRow(
        id=promise.pk,
        text=promise.text,
        promised_by=promise.promised_by_id,
        promised_by_name=promise.promised_by.full_name,
        due_at=promise.due_at,
        kept_at=promise.kept_at,
        contact_id=promise.contact_id,
        case=names.cases.get(promise.case_id) if promise.case_id else None,
        customer=names.customer_of(promise),
        has_hidden_customer=names.hides_customer_of(promise),
    )
