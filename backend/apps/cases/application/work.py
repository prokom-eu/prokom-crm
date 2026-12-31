"""What other apps may ask when they work on a case (docs/03 §3)."""

from collections.abc import Collection
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from uuid import UUID

from django.db.models import F

from apps.cases.domain.progress import CaseState
from apps.cases.models import Case
from apps.cases.permissions import CASES_VIEW, MODULE
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.modules.application.queries import is_on
from core.permissions.application.access import has_permission
from core.permissions.application.records import RecordDeniedError, visible

# The rest waits for the next round.
_MOST_AT_ONCE = 500
_STILL_NEWS = timedelta(days=1)


@dataclass(frozen=True, slots=True)
class CaseForWork:
    id: UUID
    number: str
    # Never changes, so it may be copied: it says who sees what belongs to the case.
    line: BusinessLine
    customer_id: UUID | None
    owner_id: UUID | None
    is_open: bool
    # The first answer that we have promised; empty once the customer has got it.
    answer_by: datetime | None


@dataclass(frozen=True, slots=True)
class NamedCase:
    id: UUID
    number: str
    title: str = field(repr=False)
    customer_id: UUID | None


def named_cases(user: StaffUser, ids: Collection[UUID]) -> dict[UUID, NamedCase]:
    """Only those that this person may see."""
    if not is_on(MODULE.code, user) or not has_permission(user, CASES_VIEW):
        return {}
    cases = visible(user, Case.objects.filter(pk__in=ids))
    return {one.pk: NamedCase(one.pk, one.number, one.title, one.customer_id) for one in cases}


def case_for_work(user: StaffUser, case_id: UUID) -> CaseForWork:
    if not has_permission(user, CASES_VIEW):
        raise RecordDeniedError
    return _for_work(visible(user, Case.objects.filter(pk=case_id)).first())


def case_for_change(user: StaffUser, case_id: UUID) -> CaseForWork:
    """Locked until the end of the action that asks: it adds something that needs an open case."""
    if not has_permission(user, CASES_VIEW):
        raise RecordDeniedError
    seen = visible(user, Case.objects.filter(pk=case_id))
    return _for_work(seen.select_for_update(no_key=True, of=("self",)).first())


def case_for_rule(case_id: UUID) -> CaseForWork:
    """For an automation, which has no records of its own. Never for an answer to a person."""
    return _for_work(Case.objects.filter(pk=case_id).first())


def late_without_answer(now: datetime) -> list[UUID]:
    """Those that the system has not noticed yet, from the longest waiting one."""
    late = Case.objects.filter(
        state=CaseState.OPEN,
        answered_at__isnull=True,
        answer_missed_at__isnull=True,
        answer_by__lte=now,
    )
    return [*late.order_by("answer_by").values_list("pk", flat=True)[:_MOST_AT_ONCE]]


def number_if_news(case_id: UUID, *, missed_at: datetime) -> str | None:
    """Empty when there is nothing to warn about any more, or there never was.

    A case written down when its time had already passed is no news to whoever wrote it, and an
    old backlog would bury the warnings about access that lie in the same place.
    """
    news = Case.objects.filter(
        pk=case_id,
        state=CaseState.OPEN,
        answered_at__isnull=True,
        answer_by__gt=missed_at - _STILL_NEWS,
    ).filter(answer_by__gt=F("created_at"))
    return news.values_list("number", flat=True).first()


def _for_work(case: Case | None) -> CaseForWork:
    if case is None:
        raise RecordDeniedError
    return CaseForWork(
        id=case.pk,
        number=case.number,
        line=BusinessLine(case.line),
        customer_id=case.customer_id,
        owner_id=case.owner_id,
        is_open=case.state == CaseState.OPEN,
        answer_by=None if case.answered_at else case.answer_by,
    )


def people_who_see(case_id: UUID, people: Collection[UUID]) -> list[StaffUser]:
    team = StaffUser.objects.filter(pk__in=people).order_by("pk")
    return [
        one
        for one in team
        if has_permission(one, CASES_VIEW)
        and visible(one, Case.objects.filter(pk=case_id)).exists()
    ]
