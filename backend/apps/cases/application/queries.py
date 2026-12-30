from uuid import UUID

from django.db.models import Q, QuerySet

from apps.cases.application.dto import (
    CaseCard,
    CaseFilters,
    CasePage,
    CaseRow,
    GateOnScreen,
    Process,
    Reason,
    StageOnScreen,
)
from apps.cases.domain.progress import (
    SEEN_BY_SYSTEM,
    CaseKind,
    CaseSource,
    CaseState,
    GateRule,
    Outcome,
)
from apps.cases.models import Case, OutcomeReason, Pipeline, Stage
from apps.cases.permissions import CASES_ASSIGN, CASES_EDIT, CASES_VIEW
from apps.customers.application.work import NamedCustomer, cards_of_customer, named_customers
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.permissions.application.access import has_permission, require_permission
from core.permissions.application.records import get_visible, visible
from core.permissions.application.team import PossibleOwner, lines_of, people_who

PAGE = 100


def processes(user: StaffUser) -> list[Process]:
    """Stages of the lines of this person: columns of the board."""
    require_permission(user, CASES_VIEW)
    pipelines = Pipeline.objects.filter(line__in=lines_of(user))
    return [
        Process(BusinessLine(one.line), CaseKind(one.kind), one.name, _stages(one))
        for one in pipelines.prefetch_related("stages__gates").order_by("line", "kind")
    ]


def reasons(user: StaffUser) -> list[Reason]:
    require_permission(user, CASES_VIEW)
    used = OutcomeReason.objects.filter(is_active=True).order_by("outcome", "pk")
    return [Reason(one.pk, Outcome(one.outcome), one.name) for one in used]


def possible_owners(user: StaffUser) -> list[PossibleOwner]:
    require_permission(user, CASES_VIEW)
    return people_who(CASES_VIEW)


def case_list(user: StaffUser, filters: CaseFilters, *, after: UUID | None = None) -> CasePage:
    """The newest first. `after` is the last one that the person already has on the screen.

    The board and the list ask the same question, so they never show other cases.
    """
    require_permission(user, CASES_VIEW)
    found = _found(user, visible(user, Case.objects.filter(state=filters.state)), filters)
    if after:
        # why: a number of a page would skip or repeat a case when somebody adds another one.
        found = found.filter(pk__lt=after)
    # One more than the page says whether there is a next one.
    read = list(found.select_related("owner").order_by("-id")[: PAGE + 1])
    customers = named_customers(user, {one.customer_id for one in read if one.customer_id})
    return CasePage(tuple(_row(one, customers) for one in read[:PAGE]), has_more=len(read) > PAGE)


def case_card(user: StaffUser, case_id: UUID) -> CaseCard:
    require_permission(user, CASES_VIEW)
    case = get_visible(user, Case.objects.select_related("owner", "reason"), case_id)
    row = _row(case, named_customers(user, {case.customer_id} if case.customer_id else set()))
    may_edit = has_permission(user, CASES_EDIT)
    return CaseCard(
        row=row,
        description=case.description,
        source=CaseSource(case.source),
        confirmed=tuple(map(GateRule, case.confirmed)),
        has_hidden_customer=case.customer_id is not None and row.customer is None,
        reported_at=case.reported_at,
        closed_at=case.closed_at,
        reason=case.reason.name if case.reason else "",
        why=case.why,
        may_give=may_edit and (case.owner_id == user.pk or has_permission(user, CASES_ASSIGN)),
    )


def _found(user: StaffUser, cases: QuerySet[Case], filters: CaseFilters) -> QuerySet[Case]:
    wanted = {"line": filters.line, "kind": filters.kind, "owner": filters.owner_id}
    cases = cases.filter(**{name: value for name, value in wanted.items() if value})
    if filters.only_to_take:
        cases = cases.filter(owner=None)
    if filters.customer_id:
        cases = cases.filter(customer_id__in=cards_of_customer(user, filters.customer_id))
    if text := filters.text.strip():
        cases = cases.filter(Q(title__icontains=text) | Q(number__icontains=text))
    return cases


def _row(case: Case, customers: dict[UUID, NamedCustomer]) -> CaseRow:
    return CaseRow(
        id=case.pk,
        version=case.version,
        number=case.number,
        title=case.title,
        line=BusinessLine(case.line),
        kind=CaseKind(case.kind),
        stage_id=case.stage_id,
        state=CaseState(case.state),
        customer=customers.get(case.customer_id) if case.customer_id else None,
        owner_id=case.owner_id,
        owner_name=case.owner.full_name if case.owner else "",
        next_step=case.next_step,
        next_step_at=case.next_step_at,
        answer_by=case.answer_by,
        answered_at=case.answered_at,
        estimated_net=case.estimated_net,
    )


def _stages(pipeline: Pipeline) -> tuple[StageOnScreen, ...]:
    stages = sorted(pipeline.stages.all(), key=lambda one: one.position)
    return tuple(
        StageOnScreen(one.pk, one.name, is_final=one.is_final, gates=_gates(one)) for one in stages
    )


def _gates(stage: Stage) -> tuple[GateOnScreen, ...]:
    gates = sorted(stage.gates.all(), key=lambda one: one.pk)
    return tuple(
        GateOnScreen(rule, one.message, is_confirmed_by_person=rule not in SEEN_BY_SYSTEM)
        for one in gates
        for rule in [GateRule(one.rule)]
    )
