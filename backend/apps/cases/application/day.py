"""What the screen of the day asks this app about (docs/06 §5). Never an amount."""

from dataclasses import dataclass, field
from datetime import datetime
from functools import reduce
from operator import or_
from uuid import UUID

from django.db.models import Case as Condition
from django.db.models import Q, QuerySet, When
from django.db.models.functions import Coalesce, Least

from apps.cases.domain.progress import CaseKind, CaseState
from apps.cases.models import Case
from apps.cases.permissions import CASES_VIEW, MODULE
from apps.customers.application.work import NamedCustomer, named_customers
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.modules.application.queries import is_on
from core.permissions.application.access import has_permission
from core.permissions.application.records import visible
from core.permissions.application.team import people_who

MOST = 200


@dataclass(frozen=True, slots=True, kw_only=True)
class CaseOfDay:
    id: UUID
    version: int
    number: str
    title: str = field(repr=False)
    line: BusinessLine
    kind: CaseKind
    stage_id: UUID
    customer: NamedCustomer | None
    has_hidden_customer: bool
    # Empty when nobody has taken it yet.
    owner_id: UUID | None
    owner_name: str = field(repr=False)
    next_step: str = field(repr=False)
    next_step_at: datetime | None
    reported_at: datetime
    answer_by: datetime
    answered_at: datetime | None


@dataclass(frozen=True, slots=True, kw_only=True)
class DayCases:
    waiting: tuple[CaseOfDay, ...] = ()
    closed: tuple[CaseOfDay, ...] = ()
    has_more: bool = False


def day_cases(
    user: StaffUser,
    *,
    person_id: UUID | None,
    with_free: bool,
    until: datetime,
    since: datetime,
) -> DayCases:
    """Of one person, or of everybody whose cases this user may see. Nothing without the right.

    `with_free`: also those that nobody has taken yet.
    """
    if not _is_open(user):
        return DayCases()
    whose = Q(owner=person_id) if person_id else Q(owner__isnull=False)
    waits = Q(answered_at=None) | Q(next_step_at__lt=until)
    opened = Case.objects.filter(whose | Q(owner=None) if with_free else whose, waits)
    # The nearest term first, so a list that is too long loses the least urgent. The term of
    # an answer that has been given counts no more.
    nearest = Condition(
        When(answered_at=None, then=Least(Coalesce("next_step_at", "answer_by"), "answer_by")),
        default="next_step_at",
    )
    waiting = _rows(user, opened.filter(state=CaseState.OPEN).order_by(nearest, "id"))
    closed = Case.objects.filter(whose, closed_at__gte=since).order_by("-closed_at", "id")
    return DayCases(
        waiting=waiting[:MOST], closed=_rows(user, closed)[:MOST], has_more=len(waiting) > MOST
    )


def cases_left_alone(user: StaffUser) -> DayCases:
    """Open ones whose owner has left the company or may no longer see them."""
    if not _is_open(user):
        return DayCases()
    able = people_who(CASES_VIEW)
    left = [
        Q(line=line) & ~Q(owner__in=[one.id for one in able if line in one.lines])
        for line in BusinessLine
    ]
    cases = Case.objects.filter(reduce(or_, left), state=CaseState.OPEN, owner__isnull=False)
    left_alone = _rows(user, cases.order_by("answer_by", "id"))
    return DayCases(waiting=left_alone[:MOST], has_more=len(left_alone) > MOST)


def _is_open(user: StaffUser) -> bool:
    return is_on(MODULE.code, user) and has_permission(user, CASES_VIEW)


def _rows(user: StaffUser, cases: QuerySet[Case]) -> tuple[CaseOfDay, ...]:
    """One more than the screen gets, which says that there are more."""
    read = list(visible(user, cases.select_related("owner"))[: MOST + 1])
    names = named_customers(user, {one.customer_id for one in read if one.customer_id})
    return tuple(_row(one, names) for one in read)


def _row(case: Case, names: dict[UUID, NamedCustomer]) -> CaseOfDay:
    customer = names.get(case.customer_id) if case.customer_id else None
    return CaseOfDay(
        id=case.pk,
        version=case.version,
        number=case.number,
        title=case.title,
        line=BusinessLine(case.line),
        kind=CaseKind(case.kind),
        stage_id=case.stage_id,
        customer=customer,
        has_hidden_customer=case.customer_id is not None and customer is None,
        owner_id=case.owner_id,
        owner_name=case.owner.full_name if case.owner else "",
        next_step=case.next_step,
        next_step_at=case.next_step_at,
        reported_at=case.reported_at,
        answer_by=case.answer_by,
        answered_at=case.answered_at,
    )
