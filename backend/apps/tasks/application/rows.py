"""Tasks and promises as rows of a screen, with the names of what they are about."""

from dataclasses import dataclass
from uuid import UUID

from django.db.models import F, QuerySet

from apps.cases.application.work import NamedCase, named_cases
from apps.customers.application.work import NamedCustomer, named_customers
from apps.tasks.application.dto import PromiseRow, TaskRow
from apps.tasks.domain.kinds import Origin
from apps.tasks.models import Promise, Task
from core.auth.models import StaffUser
from core.permissions.application.records import visible

# Nobody works through more at once; `has_more` tells the screen to say so.
MOST = 200


@dataclass(frozen=True, slots=True)
class WorkRows:
    tasks: tuple[TaskRow, ...]
    promises: tuple[PromiseRow, ...]
    has_more: bool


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


def work_rows(user: StaffUser, tasks: QuerySet[Task], promises: QuerySet[Promise]) -> WorkRows:
    """Only those that this person may see; what is still open comes first."""
    read_tasks, read_promises = _tasks(user, tasks), _promises(user, promises)
    names = _names(user, [*read_tasks, *read_promises])
    return WorkRows(
        tasks=tuple(_task(one, names) for one in read_tasks[:MOST]),
        promises=tuple(_promise(one, names) for one in read_promises[:MOST]),
        has_more=max(len(read_tasks), len(read_promises)) > MOST,
    )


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
