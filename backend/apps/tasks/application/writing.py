"""Steps shared by the actions of this app."""

from collections.abc import Collection
from datetime import datetime, timedelta
from typing import TypedDict
from uuid import UUID

from apps.cases.application.work import case_for_rule, case_for_work, people_who_see
from apps.customers.application.work import customer_for_work, is_person_of, sees_customer
from apps.tasks.application.dto import CASE, CUSTOMER
from apps.tasks.application.errors import (
    DeadlineInThePastError,
    DeadlineTooFarError,
    PersonWithoutAccessError,
    TextMissingError,
    TextTooLongError,
    TooManyMentionedError,
    UnknownContactError,
    UnknownSubjectError,
)
from apps.tasks.domain.kinds import Origin
from apps.tasks.models import Attached, Promise, Task
from apps.tasks.permissions import TASKS_VIEW
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.domain.clock import require_zone
from core.domain.ids import ObjectRef
from core.events.domain.actor import ActorKind
from core.permissions.application.access import has_permission
from core.permissions.application.records import RecordDeniedError

LONGEST_LINE, LONGEST_COMMENT, MOST_MENTIONED = 300, 5000, 20
_FURTHEST = timedelta(days=5 * 365)


class Place(TypedDict):
    """Where a row belongs."""

    subject_kind: str
    subject_id: UUID | None
    line: str
    customer_id: UUID | None
    case_id: UUID | None


def place_of(ctx: Context, about: ObjectRef | None) -> Place:
    """Refuses a record that the person may not see."""
    line, customer_id, case_id = "", None, None
    if about is None:
        return _place(None, line, customer_id, case_id)
    if about.kind == CASE:
        case = case_for_work(ctx.user, about.id) if ctx.user else case_for_rule(about.id)
        return _place(about, case.line, case.customer_id, case.id)
    if about.kind == CUSTOMER:
        customer = customer_for_work(ctx.user, about.id)
        return _place(ObjectRef(CUSTOMER, customer.id), line, customer.id, case_id)
    raise UnknownSubjectError


def _place(
    about: ObjectRef | None, line: str, customer_id: UUID | None, case_id: UUID | None
) -> Place:
    return Place(
        subject_kind=about.kind if about else "",
        subject_id=about.id if about else None,
        line=line,
        customer_id=customer_id,
        case_id=case_id,
    )


def person_for(row: Attached | Place, person_id: UUID) -> StaffUser:
    """Somebody who will see the task and what it is about."""
    place = row if isinstance(row, dict) else _place_of_row(row)
    person = StaffUser.objects.filter(pk=person_id).first()
    if person is None or not has_permission(person, TASKS_VIEW):
        raise PersonWithoutAccessError
    case_id, customer_id = place["case_id"], place["customer_id"]
    if case_id:
        sees = bool(people_who_see(case_id, [person_id]))
    else:
        sees = customer_id is None or sees_customer(person, customer_id)
    if not sees:
        raise PersonWithoutAccessError
    return person


def _place_of_row(row: Attached) -> Place:
    return Place(
        subject_kind=row.subject_kind,
        subject_id=row.subject_id,
        line=row.line,
        customer_id=row.customer_id,
        case_id=row.case_id,
    )


def one_line(text: str) -> str:
    return _written(" ".join(text.split()), LONGEST_LINE)


def many_lines(text: str) -> str:
    return _written(text.strip(), LONGEST_COMMENT)


def _written(text: str, longest: int) -> str:
    # why: the database does not keep this character, and nobody types it.
    text = text.replace("\0", "")
    # Characters that nobody sees, e.g. a space of no width, are not a text.
    if not any(one.isprintable() and not one.isspace() for one in text):
        raise TextMissingError
    if len(text) > longest:
        raise TextTooLongError
    return text


def deadline(ctx: Context, at: datetime) -> datetime:
    require_zone(at)
    # why: a reaction may come late, after a long break, and its task is needed all the more.
    if ctx.user and at <= ctx.clock.now():
        raise DeadlineInThePastError
    if at > ctx.clock.now() + _FURTHEST:
        raise DeadlineTooFarError
    return at


def origin_of(ctx: Context) -> Origin:
    return {
        ActorKind.HUMAN: Origin.PERSON,
        ActorKind.AGENT: Origin.AGENT,
        ActorKind.AUTOMATION: Origin.RULE,
    }[ctx.actor.kind]


def locked_task(ctx: Context, task_id: UUID) -> Task:
    """Nobody else changes it until the end of the action."""
    task = Task.objects.select_for_update(no_key=True, of=("self",)).filter(pk=task_id).first()
    if task is None:
        raise RecordDeniedError
    ctx.require_object(task)
    return task


def locked_promise(ctx: Context, promise_id: UUID) -> Promise:
    rows = Promise.objects.select_for_update(no_key=True, of=("self",))
    promise = rows.filter(pk=promise_id).first()
    if promise is None:
        raise RecordDeniedError
    ctx.require_object(promise)
    return promise


def person_of_customer(place: Place, contact_id: UUID | None) -> UUID | None:
    if contact_id is None:
        return None
    customer_id = place["customer_id"]
    if customer_id is None or not is_person_of(contact_id, customer_id):
        raise UnknownContactError
    return contact_id


def colleagues(mentioned: Collection[UUID]) -> list[UUID]:
    """The log keeps them for ever, so only accounts that exist and not without end."""
    if len(mentioned) > MOST_MENTIONED:
        raise TooManyMentionedError
    known = StaffUser.objects.filter(pk__in=mentioned).order_by("pk")
    return list(known.values_list("pk", flat=True))
