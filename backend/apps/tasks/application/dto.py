from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from apps.cases.application.work import NamedCase
from apps.customers.application.work import NamedCustomer
from apps.tasks.domain.kinds import Origin
from core.domain.ids import ObjectRef


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskData:
    title: str = field(repr=False)
    assignee_id: UUID
    due_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class PromiseData:
    text: str = field(repr=False)
    promised_by: UUID
    due_at: datetime
    contact_id: UUID | None = None


# What a task may be about. Offers and drafts join with their apps.
CASE, CUSTOMER = "case", "customer"


def about_case(case_id: UUID) -> ObjectRef:
    return ObjectRef(CASE, case_id)


@dataclass(frozen=True, slots=True, kw_only=True)
class TaskRow:
    id: UUID
    version: int
    title: str = field(repr=False)
    assignee_id: UUID
    assignee_name: str = field(repr=False)
    due_at: datetime
    done_at: datetime | None
    origin: Origin
    # None also when the task belongs to one that this person may not see.
    case: NamedCase | None
    customer: NamedCustomer | None
    # So the screen does not say "without a customer" when there is one.
    has_hidden_customer: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class PromiseRow:
    id: UUID
    text: str = field(repr=False)
    promised_by: UUID
    promised_by_name: str = field(repr=False)
    due_at: datetime
    kept_at: datetime | None
    contact_id: UUID | None
    case: NamedCase | None
    customer: NamedCustomer | None
    has_hidden_customer: bool


@dataclass(frozen=True, slots=True)
class CommentRow:
    id: UUID
    author_id: UUID
    author_name: str = field(repr=False)
    text: str = field(repr=False)
    created_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class MyWork:
    tasks: tuple[TaskRow, ...]
    broken_promises: tuple[PromiseRow, ...]
    has_more: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class DayWork:
    """For the screen of the day: what has to be done until a moment and what is done already."""

    tasks: tuple[TaskRow, ...] = ()
    promises: tuple[PromiseRow, ...] = ()
    done: tuple[TaskRow, ...] = ()
    kept: tuple[PromiseRow, ...] = ()
    has_more: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class CaseWork:
    tasks: tuple[TaskRow, ...]
    promises: tuple[PromiseRow, ...]
    has_more: bool


@dataclass(frozen=True, slots=True)
class CommentPage:
    comments: tuple[CommentRow, ...]
    has_more: bool
