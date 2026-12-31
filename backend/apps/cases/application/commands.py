from collections.abc import Set
from datetime import datetime, timedelta
from uuid import UUID

from apps.cases.application.answer_time import answer_by
from apps.cases.application.dto import CaseData, NextStep
from apps.cases.application.errors import (
    AnswerNotMissedError,
    CaseAnsweredError,
    CaseNextStepMissingError,
    CaseNotTakenError,
    CaseOpenError,
    CaseOwnerMissingError,
    CaseTakenError,
    CaseUnchangedError,
    InvalidAnswerTimeError,
    InvalidOutcomeReasonError,
    ProcessMissingError,
    ReportedInTheFutureError,
    ReportedTooLongAgoError,
    StageOfOtherProcessError,
)
from apps.cases.application.events import (
    ANSWER_MISSED,
    CASE_ANSWERED,
    CASE_ASSIGNED,
    CASE_CHANGED,
    CASE_CLOSED,
    CASE_CREATED,
    CASE_REOPENED,
    NEXT_STEP_SET,
    STAGE_CHANGED,
)
from apps.cases.application.writing import (
    LONGEST_WHY,
    ask_again,
    give_to,
    go_back,
    led_case,
    locked_case,
    next_number,
    one_line,
    open_case,
    ref,
    require_gates_open,
    require_may_give,
    require_owner_sees,
    require_version,
    save_change,
    staff_member,
    write_data,
    write_next_step,
)
from apps.cases.domain.progress import CaseKind, CaseState, GateRule, Outcome, confirmable
from apps.cases.models import Case, OutcomeReason, Stage
from apps.cases.permissions import CASES_EDIT
from core.actions.application.command import command
from core.actions.application.context import Context, HumanOnlyError
from core.domain.clock import require_zone
from core.domain.lines import BusinessLine
from core.events.domain.actor import ActorKind
from core.permissions.application.access import has_line
from core.permissions.application.records import RecordDeniedError

_OLDEST_REPORT = timedelta(days=366)


@command(
    name="cases.create",
    description="Zakłada sprawę: z opiekunem i następnym krokiem albo do wzięcia",
    permission=CASES_EDIT,
    emits=CASE_CREATED.name,
    idempotent=True,
    human_only=False,
)
def create_case(  # noqa: PLR0913 why: each of them is a separate decision
    ctx: Context,
    *,
    line: BusinessLine,
    kind: CaseKind,
    case: CaseData,
    owner_id: UUID | None = None,
    next_step: NextStep | None = None,
    reported_at: datetime | None = None,
) -> UUID:
    if ctx.user and not has_line(ctx.user, line):
        raise RecordDeniedError
    now = ctx.clock.now()
    first = Stage.objects.filter(pipeline__line=line, pipeline__kind=kind).order_by("position")
    stage = first.first()
    if stage is None:
        raise ProcessMissingError
    since = reported_at or now
    require_zone(since)
    if since > now:
        raise ReportedInTheFutureError
    if since < now - _OLDEST_REPORT:
        raise ReportedTooLongAgoError
    added = Case(
        line=line,
        kind=kind,
        stage=stage,
        reported_at=since,
        answer_by=answer_by(line, since),
        created_at=now,
    )
    write_data(ctx, added, case)
    if owner_id:
        if next_step is None:
            raise CaseNextStepMissingError
        write_next_step(ctx, added, next_step)
        give_to(added, staff_member(owner_id))
    elif next_step:
        raise CaseOwnerMissingError
    added.number = next_number(ctx)
    added.save()
    require_owner_sees(added)
    ctx.record(
        CASE_CREATED.name,
        subject=ref(added),
        customer_id=added.customer_id,
        case_id=added.pk,
        after={
            "line": line,
            "kind": kind,
            "stage_id": str(stage.pk),
            "owner_id": str(owner_id) if owner_id else None,
            "source": case.source,
            "answer_by": added.answer_by.isoformat(),
        },
    )
    return added.pk


@command(
    name="cases.edit",
    description="Zmienia opis, klienta albo wartość sprawy",
    permission=CASES_EDIT,
    emits=CASE_CHANGED.name,
    idempotent=False,
    human_only=False,
)
def edit_case(ctx: Context, *, case_id: UUID, version: int, case: CaseData) -> None:
    changing = open_case(ctx, case_id)
    require_version(changing, version)
    previous, stage_id = changing.customer_id, changing.stage_id
    changed = write_data(ctx, changing, case)
    if not changed:
        raise CaseUnchangedError
    before: dict[str, object] = {}
    if "customer_id" in changed:
        before["customer_id"] = str(previous) if previous else None
    if previous and before:
        # why: what the previous customer has accepted says nothing about this one.
        ask_again(ctx, changing)
    stepped_back = changing.stage_id != stage_id
    if stepped_back:
        before["stage_id"] = str(stage_id)
    save_change(changing)
    ctx.record(
        CASE_CHANGED.name,
        subject=ref(changing),
        customer_id=changing.customer_id,
        case_id=changing.pk,
        before=before or None,
        after={"stage_id": str(changing.stage_id)} if stepped_back else None,
        data={"fields": sorted(name.removesuffix("_id") for name in changed)},
    )


@command(
    name="cases.take",
    description="Bierze nową sprawę, której nikt jeszcze nie prowadzi",
    permission=CASES_EDIT,
    emits=CASE_ASSIGNED.name,
    idempotent=False,
    human_only=True,
)
def take_case(ctx: Context, *, case_id: UUID) -> None:
    """Two people at once: the second one learns who was first."""
    case, person = open_case(ctx, case_id), ctx.require_person()
    if case.owner == person:
        raise CaseUnchangedError
    if case.owner is not None:
        raise CaseTakenError(owner=case.owner.full_name)
    give_to(case, person)
    _record_owner(ctx, case, previous=None)


@command(
    name="cases.assign",
    description="Przekazuje sprawę innemu opiekunowi",
    permission=CASES_EDIT,
    emits=CASE_ASSIGNED.name,
    idempotent=False,
    human_only=True,
)
def assign_case(ctx: Context, *, case_id: UUID, owner_id: UUID) -> None:
    case = open_case(ctx, case_id)
    previous = case.owner_id
    require_may_give(ctx, case)
    if previous == owner_id:
        raise CaseUnchangedError
    give_to(case, staff_member(owner_id))
    _record_owner(ctx, case, previous=previous)


@command(
    name="cases.set_next_step",
    description="Ustala, co i do kiedy robimy dalej",
    permission=CASES_EDIT,
    emits=NEXT_STEP_SET.name,
    idempotent=False,
    human_only=False,
)
def set_next_step(ctx: Context, *, case_id: UUID, version: int, next_step: NextStep) -> None:
    case = led_case(ctx, case_id, version)
    write_next_step(ctx, case, next_step)
    save_change(case)
    ctx.record(
        NEXT_STEP_SET.name,
        subject=ref(case),
        customer_id=case.customer_id,
        case_id=case.pk,
        data={"at": next_step.at.isoformat()},
    )


@command(
    name="cases.change_stage",
    description="Przenosi sprawę na inny etap, jeśli ma to, czego etap wymaga",
    permission=CASES_EDIT,
    emits=STAGE_CHANGED.name,
    idempotent=False,
    human_only=False,
)
def change_stage(
    ctx: Context,
    *,
    case_id: UUID,
    version: int,
    stage_id: UUID,
    confirmed: Set[GateRule] = frozenset(),
) -> None:
    """`confirmed` is what the person has just said, e.g. that the offer is accepted."""
    if confirmed and ctx.actor.kind is not ActorKind.HUMAN:
        # why: money and signatures are confirmed by somebody who has seen them.
        raise HumanOnlyError(permission=CASES_EDIT)
    case = led_case(ctx, case_id, version)
    previous = case.stage
    target = Stage.objects.filter(pk=stage_id, pipeline=previous.pipeline_id).first()
    if target is None:
        raise StageOfOtherProcessError
    if target == previous:
        raise CaseUnchangedError
    said = confirmable(confirmed) - {*case.confirmed}
    case.confirmed = sorted({*case.confirmed, *said})
    require_gates_open(ctx, case, target)
    if target.position < previous.position:
        go_back(case, target)
        said = said & {*case.confirmed}
    case.stage = target
    save_change(case)
    ctx.record(
        STAGE_CHANGED.name,
        subject=ref(case),
        customer_id=case.customer_id,
        case_id=case.pk,
        before={"stage_id": str(previous.pk)},
        after={"stage_id": str(target.pk)},
        data={"confirmed": sorted(said)},
    )


@command(
    name="cases.note_answer",
    description="Zapisuje pierwszą odpowiedź klientowi",
    permission=CASES_EDIT,
    emits=CASE_ANSWERED.name,
    idempotent=False,
    human_only=False,
)
def note_answer(ctx: Context, *, case_id: UUID, answered_at: datetime | None = None) -> None:
    if ctx.actor.kind is ActorKind.AGENT:
        raise HumanOnlyError(permission=CASES_EDIT)
    case = open_case(ctx, case_id)
    if case.owner_id is None:
        raise CaseNotTakenError
    if case.answered_at:
        raise CaseAnsweredError
    now = ctx.clock.now()
    at = answered_at or now
    require_zone(at)
    if not case.reported_at <= at <= now:
        raise InvalidAnswerTimeError
    case.answered_at = at
    save_change(case)
    ctx.record(
        CASE_ANSWERED.name,
        subject=ref(case),
        customer_id=case.customer_id,
        case_id=case.pk,
        data={"answered_at": at.isoformat()},
    )


@command(
    name="cases.miss_answer",
    description="Odnotowuje, że minął termin odpowiedzi obiecanej klientowi",
    permission=CASES_EDIT,
    emits=ANSWER_MISSED.name,
    idempotent=False,
    human_only=False,
)
def miss_answer(ctx: Context, *, case_id: UUID) -> None:
    if ctx.actor.kind is ActorKind.AGENT:
        raise HumanOnlyError(permission=CASES_EDIT)
    case = open_case(ctx, case_id)
    now = ctx.clock.now()
    if case.answered_at or case.answer_missed_at or case.answer_by > now:
        raise AnswerNotMissedError
    case.answer_missed_at = now
    # why: without a new version, or a person who is just writing would get a conflict.
    case.save(update_fields=["answer_missed_at"])
    ctx.record(
        ANSWER_MISSED.name,
        subject=ref(case),
        customer_id=case.customer_id,
        case_id=case.pk,
        data={"answer_by": case.answer_by.isoformat()},
    )


@command(
    name="cases.close",
    description="Zamyka sprawę z wynikiem i powodem",
    permission=CASES_EDIT,
    emits=CASE_CLOSED.name,
    idempotent=False,
    human_only=True,
)
def close_case(  # noqa: PLR0913 why: the outcome, the reason and the sentence are three answers
    ctx: Context, *, case_id: UUID, version: int, outcome: Outcome, reason_id: UUID, why: str = ""
) -> None:
    case = led_case(ctx, case_id, version)
    reason = OutcomeReason.objects.filter(pk=reason_id, outcome=outcome, is_active=True).first()
    if reason is None:
        raise InvalidOutcomeReasonError
    case.state = CaseState(outcome)
    case.reason, case.why = reason, one_line(why, longest=LONGEST_WHY)
    case.closed_at = ctx.clock.now()
    save_change(case)
    ctx.record(
        CASE_CLOSED.name,
        subject=ref(case),
        customer_id=case.customer_id,
        case_id=case.pk,
        data={"outcome": outcome, "reason_id": str(reason.pk)},
    )


@command(
    name="cases.reopen",
    description="Otwiera zamkniętą sprawę z nowym następnym krokiem",
    permission=CASES_EDIT,
    emits=CASE_REOPENED.name,
    idempotent=False,
    human_only=True,
)
def reopen_case(
    ctx: Context, *, case_id: UUID, version: int, next_step: NextStep, owner_id: UUID | None = None
) -> None:
    """`owner_id` when somebody else will lead it now, e.g. because the last person has left."""
    case = locked_case(ctx, case_id)
    if case.state == CaseState.OPEN:
        raise CaseOpenError
    require_version(case, version)
    before = {
        "outcome": case.state,
        "reason_id": str(case.reason_id),
        "owner_id": str(case.owner_id),
        "stage_id": str(case.stage_id),
    }
    case.state, case.reason, case.why, case.closed_at = CaseState.OPEN, None, "", None
    write_next_step(ctx, case, next_step)
    if owner_id and owner_id != case.owner_id:
        # why: otherwise closing and reopening would take a case away from anybody.
        require_may_give(ctx, case)
        case.owner = staff_member(owner_id)
    ask_again(ctx, case)
    save_change(case)
    require_owner_sees(case)
    ctx.record(
        CASE_REOPENED.name,
        subject=ref(case),
        customer_id=case.customer_id,
        case_id=case.pk,
        before=before,
        after={"owner_id": str(case.owner_id), "stage_id": str(case.stage_id)},
    )


def _record_owner(ctx: Context, case: Case, *, previous: UUID | None) -> None:
    save_change(case)
    require_owner_sees(case)
    ctx.record(
        CASE_ASSIGNED.name,
        subject=ref(case),
        customer_id=case.customer_id,
        case_id=case.pk,
        before={"owner_id": str(previous) if previous else None},
        after={"owner_id": str(case.owner_id)},
    )
