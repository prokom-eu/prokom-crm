"""Steps shared by the actions of this app."""

from uuid import UUID

from apps.cases.application.dto import CaseData, NextStep
from apps.cases.application.errors import (
    CaseChangedError,
    CaseClosedError,
    CaseCustomerHiddenError,
    CaseCustomerOfOtherLineError,
    CaseNextStepInThePastError,
    CaseNextStepMissingError,
    CaseNotTakenError,
    CaseOwnerWithoutAccessError,
    CaseTextTooLongError,
    CaseTitleMissingError,
    GateClosedError,
    InvalidCaseValueError,
)
from apps.cases.domain.progress import (
    CaseState,
    Gate,
    GateRule,
    Step,
    furthest_open,
    missing_on_the_way,
    still_confirmed,
)
from apps.cases.models import Case, CaseNumber, Stage
from apps.cases.permissions import CASES_ASSIGN, CASES_VIEW
from apps.customers.application.work import (
    customer_for_work,
    has_nip,
    same_customer,
    sees_customer,
)
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.calendar.business_calendar import company_day
from core.domain.clock import require_zone
from core.domain.ids import ObjectRef
from core.permissions.application.access import has_permission
from core.permissions.application.records import RecordDeniedError, visible

# What the person who takes a new case has to do first.
FIRST_STEP = "Skontaktuj się z klientem"
LONGEST_TITLE, LONGEST_STEP, LONGEST_WHY, LONGEST_DESCRIPTION = 200, 300, 500, 5000


def ref(case: Case) -> ObjectRef:
    return ObjectRef("case", case.pk)


def next_number(ctx: Context) -> str:
    """Two people at once wait for each other here, so they never get the same one."""
    year = company_day(ctx.clock.now()).year
    CaseNumber.objects.get_or_create(year=year)
    counter = CaseNumber.objects.select_for_update().get(year=year)
    counter.last += 1
    counter.save()
    return f"S/{year}/{counter.last:05d}"


def locked_case(ctx: Context, case_id: UUID) -> Case:
    """Nobody else changes it until the end of the action."""
    case = Case.objects.select_for_update(no_key=True, of=("self",)).filter(pk=case_id).first()
    if case is None:
        raise RecordDeniedError
    ctx.require_object(case)
    return case


def open_case(ctx: Context, case_id: UUID) -> Case:
    case = locked_case(ctx, case_id)
    if case.state != CaseState.OPEN:
        raise CaseClosedError
    return case


def led_case(ctx: Context, case_id: UUID, version: int) -> Case:
    """An open case that somebody leads, as the person saw it on the screen."""
    case = open_case(ctx, case_id)
    if case.owner_id is None:
        raise CaseNotTakenError
    require_version(case, version)
    return case


def require_version(case: Case, version: int) -> None:
    if case.version != version:
        raise CaseChangedError


def save_change(case: Case) -> None:
    case.version += 1
    case.save()


def write_data(ctx: Context, case: Case, data: CaseData) -> list[str]:
    """Puts the data on the case and returns the names of the fields that differ."""
    wanted: dict[str, object] = {
        "title": _title(data.title),
        "description": _description(data.description),
        "estimated_net": _value(data),
        "source": data.source,
    }
    if not data.keeps_customer:
        wanted["customer_id"] = _customer(ctx, case, data.customer_id)
    changed = [name for name, value in wanted.items() if getattr(case, name) != value]
    for name in changed:
        setattr(case, name, wanted[name])
    return changed


def write_next_step(ctx: Context, case: Case, step: NextStep) -> None:
    text = one_line(step.text, longest=LONGEST_STEP)
    if not text:
        raise CaseNextStepMissingError
    require_zone(step.at)
    if step.at <= ctx.clock.now():
        raise CaseNextStepInThePastError
    case.next_step, case.next_step_at = text, step.at


def give_to(case: Case, owner: StaffUser) -> None:
    """Whoever gets a case that nobody has led yet has to answer the customer first."""
    case.owner = owner
    if case.next_step_at is None:
        # why: also when that moment has passed; then it is late from the start, as it should be.
        case.next_step, case.next_step_at = FIRST_STEP, case.answer_by


def require_may_give(ctx: Context, case: Case) -> None:
    """A person gives away what they lead; the cases of others need a separate right."""
    if ctx.user is None or case.owner_id != ctx.user.pk:
        ctx.require_right(CASES_ASSIGN)


def require_owner_sees(case: Case) -> None:
    """Call after saving: the same rule decides that will later show them the case."""
    owner = case.owner
    if owner is None:
        return
    sees = visible(owner, Case.objects.filter(pk=case.pk)).exists()
    if not sees or not has_permission(owner, CASES_VIEW):
        raise CaseOwnerWithoutAccessError


def staff_member(user_id: UUID) -> StaffUser:
    user = StaffUser.objects.filter(pk=user_id).first()
    if user is None:
        raise CaseOwnerWithoutAccessError
    return user


def ask_again(ctx: Context, case: Case) -> None:
    """Nothing that was confirmed counts any more, so the case goes back to where it may be."""
    case.confirmed = []
    here = case.stage
    back = furthest_open(_steps(here), start=here.position, met=_met(ctx, case))
    if back != here.position:
        case.stage = Stage.objects.get(pipeline=here.pipeline_id, position=back)


def go_back(case: Case, target: Stage) -> None:
    said = map(GateRule, case.confirmed)
    case.confirmed = sorted(still_confirmed(_steps(target), {*said}, at=target.position))


def require_gates_open(ctx: Context, case: Case, target: Stage) -> None:
    missing = missing_on_the_way(
        _steps(target),
        start=case.stage.position,
        end=target.position,
        met=_met(ctx, case),
    )
    if missing:
        raise GateClosedError(
            missing=[{"rule": gate.rule, "message": gate.message} for gate in missing]
        )


def _steps(one: Stage) -> list[Step]:
    """Of the whole process that this stage belongs to."""
    stages = Stage.objects.filter(pipeline=one.pipeline_id).prefetch_related("gates")
    return [_step(stage) for stage in stages]


def _step(stage: Stage) -> Step:
    gates = sorted(stage.gates.all(), key=lambda gate: gate.pk)
    return Step(stage.position, tuple(Gate(GateRule(one.rule), one.message) for one in gates))


def _met(ctx: Context, case: Case) -> set[GateRule]:
    met = {GateRule(rule) for rule in case.confirmed}
    if case.description:
        met.add(GateRule.HAS_NEED)
    # why: a customer they may not see counts as none, or the answer would tell about the card.
    customer = case.customer_id
    if customer and sees_customer(ctx.user, customer) and has_nip(customer):
        met.add(GateRule.HAS_NIP)
    return met


def one_line(text: str, *, longest: int) -> str:
    line = " ".join(text.split())
    if len(line) > longest:
        raise CaseTextTooLongError
    return line


def _description(text: str) -> str:
    description = text.strip()
    if len(description) > LONGEST_DESCRIPTION:
        raise CaseTextTooLongError
    return description


def _title(text: str) -> str:
    title = one_line(text, longest=LONGEST_TITLE)
    if not title:
        raise CaseTitleMissingError
    return title


def _customer(ctx: Context, case: Case, customer_id: UUID | None) -> UUID | None:
    old = case.customer_id
    if customer_id is None:
        # why: a customer they may not see shows as none, so an empty field says nothing.
        return old if old and not sees_customer(ctx.user, old) else None
    if old and not sees_customer(ctx.user, old):
        # why: they do not know that they would take somebody away. Naming the hidden one by
        # chance gets the same answer, so it confirms nothing.
        raise CaseCustomerHiddenError
    if old and same_customer(customer_id, old):
        # why: the screen knows the card that stayed after a merge, and the case may still know
        # the other one; the merge can be undone, so the case keeps what it has.
        return old
    customer = customer_for_work(ctx.user, customer_id)
    if case.line not in customer.lines:
        raise CaseCustomerOfOtherLineError
    return customer.id


def _value(data: CaseData) -> object:
    if data.estimated is None:
        return None
    if data.estimated.amount < 0 or data.estimated.currency != "PLN":
        raise InvalidCaseValueError
    return data.estimated.amount
