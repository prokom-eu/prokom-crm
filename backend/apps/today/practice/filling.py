"""Puts the practice day into the system with the same actions that people use on the screens.

So every record has its event, its author and its rights, as in ordinary work. What has happened
earlier is done by a clock that stands at that moment.
"""

from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from functools import partial
from uuid import UUID

from django.db import transaction

from apps.capture.application.commands import hand_over, reject_draft, save_draft
from apps.capture.application.dto import DraftData
from apps.capture.application.queries import draft_card
from apps.cases.application.commands import (
    change_stage,
    close_case,
    create_case,
    note_answer,
    set_next_step,
    take_case,
)
from apps.cases.application.dto import CaseData, NextStep, StageOnScreen
from apps.cases.application.kinds import CaseKind
from apps.cases.application.queries import case_card, processes, reasons
from apps.customers.application.commands import add_address, add_person, create_customer
from apps.customers.application.dto import AddressData, CardData, PersonData
from apps.customers.application.kinds import AddressKind
from apps.tasks.application.commands import (
    add_comment,
    add_task,
    finish_task,
    give_promise,
    keep_promise,
)
from apps.tasks.application.dto import CUSTOMER, PromiseData, TaskData, about_case
from apps.today.practice.cases import BOSS, CASES, SELLER, ClosedCase, PracticeCase
from apps.today.practice.customers import CUSTOMERS, FIRM, INSTALL, SHOP, PracticeCustomer
from apps.today.practice.moments import PracticeDay, days_ago
from apps.today.practice.work import (
    COMMENTS,
    DRAFTS,
    PROMISES,
    TASKS,
    PracticeComment,
    PracticeDraft,
    PracticePromise,
    PracticeTask,
)
from core.actions.application.context import Context
from core.actions.application.idempotency import already_done
from core.auth.management.commands.seed_demo import is_local_work
from core.auth.models import StaffUser
from core.calendar.clock import FixedClock
from core.domain.ids import ObjectRef
from core.domain.money import Money
from core.domain.text import plain_text
from core.permissions.application.switches import change_access
from core.permissions.roles import Role
from core.permissions.switches import Switch, SwitchKind

# Without Software: the owner and the salesperson have to see different days.
LINES_OF_SELLER = (FIRM, INSTALL, SHOP)
_CARDS_ADDED = days_ago(60, 9)
# Minutes of work after the customer has asked.
_TAKEN_AFTER, _ANSWERED_AFTER = 5, 15


class NotLocalWorkError(Exception):
    """Acting as other people is only for made-up data on the developer's own computer."""


type Step = tuple[datetime, Callable[[], None]]


@transaction.atomic
def fill(people: Mapping[Role, StaffUser], day: PracticeDay) -> bool:
    """All of it or nothing. False when it is already there, also when people have changed it."""
    if not is_local_work():
        raise NotLocalWorkError
    filling = _Filling(people, day)
    if already_done(filling.first_action(), create_customer.info.name):
        return False
    for line in LINES_OF_SELLER:
        change_access(
            people[SELLER],
            Switch(SwitchKind.LINE, line),
            enabled=True,
            actor=people[BOSS],
            clock=FixedClock(_CARDS_ADDED(day)),
        )
    # why: lists and the timeline go by the order of adding, so the oldest thing has to be first.
    for _, act in sorted(filling.steps(), key=lambda step: step[0]):
        act()
    return True


@dataclass(slots=True)
class _Filling:
    people: Mapping[Role, StaffUser]
    day: PracticeDay
    customers: dict[str, UUID] = field(default_factory=dict)
    cases: dict[str, UUID] = field(default_factory=dict)
    tasks: dict[str, UUID] = field(default_factory=dict)
    promises: dict[str, UUID] = field(default_factory=dict)

    def first_action(self) -> Context:
        return self._as(BOSS, _CARDS_ADDED(self.day), CUSTOMERS[0].name)

    def steps(self) -> Iterator[Step]:
        for customer in CUSTOMERS:
            yield _CARDS_ADDED(self.day), partial(self._add_customer, customer)
        for case in CASES:
            yield from self._story_of(case)
        for task in TASKS:
            yield task.added(self.day), partial(self._add_task, task)
            if task.done:
                yield task.done(self.day), partial(self._finish_task, task)
        for promise in PROMISES:
            yield promise.given(self.day), partial(self._give_promise, promise)
            if promise.kept:
                yield promise.kept(self.day), partial(self._keep_promise, promise)
        for comment in COMMENTS:
            yield comment.at(self.day), partial(self._comment, comment)
        for draft in DRAFTS:
            yield draft.written(self.day), partial(self._save_draft, draft)

    def _as(self, who: Role, at: datetime, key: str = "") -> Context:
        return Context.for_person(
            self.people[who], clock=FixedClock(at), idempotency_key=f"seed_day:{key}"
        )

    def _add_customer(self, customer: PracticeCustomer) -> None:
        ctx = self._as(BOSS, _CARDS_ADDED(self.day), customer.name)
        card = CardData(
            kind=customer.kind,
            name=customer.name,
            lines=customer.lines,
            source=customer.source,
            nip=customer.nip,
            how_to_talk=customer.how_to_talk,
            payer=self.customers.get(customer.payer),
        )
        owner = SELLER if {*customer.lines} <= {*LINES_OF_SELLER} else BOSS
        added: UUID = create_customer(
            ctx, card=card, owner_id=self.people[owner].pk, person=_person(customer.person)
        )
        self.customers[customer.name] = added
        address = AddressData(kind=AddressKind.HEADQUARTERS, city=customer.city)
        add_address(ctx, customer_id=added, address=address)
        if customer.second_person:
            add_person(ctx, customer_id=added, person=_person(customer.second_person))

    def _story_of(self, case: PracticeCase) -> Iterator[Step]:
        since = case.reported(self.day)
        yield since, partial(self._add_case, case, since)
        if case.owner is None:
            return
        yield from self._acted(case.owner, since, _TAKEN_AFTER, partial(self._take, case))
        if case.is_answered:
            yield from self._acted(case.owner, since, _ANSWERED_AFTER, partial(self._answer, case))
        end = self._end_of(case)
        moves = [partial(self._move, case, stage) for stage in self._way_to(case)]
        if case.step:
            text, due = case.step
            moves.append(partial(self._plan, case, NextStep(text, due(self.day))))
        # Spread evenly over the time that the case has had, always in the hours of work.
        whole = self.day.calendar.working_minutes_between(since, end)
        for number, move in enumerate(moves, start=1):
            yield from self._acted(case.owner, since, whole * number // (len(moves) + 1), move)
        if isinstance(case, ClosedCase):
            yield end, partial(self._close, case, self._as(case.owner, end))

    def _acted(
        self, who: Role, since: datetime, minutes: int, act: Callable[[Context], None]
    ) -> Iterator[Step]:
        at = self.day.calendar.add_working_minutes(since, minutes)
        yield at, partial(act, self._as(who, at))

    def _end_of(self, case: PracticeCase) -> datetime:
        if isinstance(case, ClosedCase):
            return case.closed(self.day)
        # why: a step that is late now had to be planned before its term.
        return min(self.day.now, case.step[1](self.day)) if case.step else self.day.now

    def _way_to(self, case: PracticeCase) -> list[StageOnScreen]:
        """Stages after the first one, up to that of the case."""
        if not case.stage:
            return []
        [process] = [one for one in processes(self.people[BOSS]) if one.line is case.line]
        names = [stage.name for stage in process.stages]
        return list(process.stages[1 : names.index(case.stage) + 1])

    def _add_case(self, case: PracticeCase, at: datetime) -> None:
        data = CaseData(
            title=case.title,
            description=case.need,
            customer_id=self.customers[case.customer] if case.customer else None,
            estimated=Money(Decimal(case.worth)) if case.worth else None,
            source=case.source,
        )
        self.cases[case.title] = create_case(
            self._as(case.owner or BOSS, at, case.title),
            line=case.line,
            kind=CaseKind.SALE,
            case=data,
        )

    def _take(self, case: PracticeCase, ctx: Context) -> None:
        take_case(ctx, case_id=self.cases[case.title])

    def _answer(self, case: PracticeCase, ctx: Context) -> None:
        note_answer(ctx, case_id=self.cases[case.title])

    def _move(self, case: PracticeCase, stage: StageOnScreen, ctx: Context) -> None:
        said = {gate.rule for gate in stage.gates if gate.is_confirmed_by_person}
        case_id, version = self._as_on_screen(case)
        change_stage(ctx, case_id=case_id, version=version, stage_id=stage.id, confirmed=said)

    def _plan(self, case: PracticeCase, step: NextStep, ctx: Context) -> None:
        case_id, version = self._as_on_screen(case)
        set_next_step(ctx, case_id=case_id, version=version, next_step=step)

    def _close(self, case: ClosedCase, ctx: Context) -> None:
        [reason] = [
            one.id
            for one in reasons(self.people[BOSS])
            if (one.outcome, one.name) == (case.outcome, case.reason)
        ]
        case_id, version = self._as_on_screen(case)
        close_case(
            ctx,
            case_id=case_id,
            version=version,
            outcome=case.outcome,
            reason_id=reason,
            why=case.why,
        )

    def _as_on_screen(self, case: PracticeCase) -> tuple[UUID, int]:
        case_id = self.cases[case.title]
        return case_id, case_card(self.people[BOSS], case_id).row.version

    def _about(self, work: PracticeTask | PracticePromise) -> ObjectRef | None:
        if work.case:
            return about_case(self.cases[work.case])
        return ObjectRef(CUSTOMER, self.customers[work.customer]) if work.customer else None

    def _add_task(self, task: PracticeTask) -> None:
        self.tasks[task.title] = add_task(
            self._as(task.added_by or task.who, task.added(self.day), task.title),
            task=TaskData(
                title=task.title,
                assignee_id=self.people[task.who].pk,
                due_at=task.due(self.day),
            ),
            about=self._about(task),
        )

    def _finish_task(self, task: PracticeTask) -> None:
        assert task.done is not None  # noqa: S101 why: planned only for a finished one
        ctx = self._as(task.who, task.done(self.day))
        finish_task(ctx, task_id=self.tasks[task.title])

    def _give_promise(self, promise: PracticePromise) -> None:
        about = self._about(promise)
        assert about is not None  # noqa: S101 why: a promise without a customer is a mistake here
        self.promises[promise.text] = give_promise(
            self._as(promise.who, promise.given(self.day), promise.text),
            promise=PromiseData(
                text=promise.text,
                promised_by=self.people[promise.who].pk,
                due_at=promise.due(self.day),
            ),
            about=about,
        )

    def _keep_promise(self, promise: PracticePromise) -> None:
        assert promise.kept is not None  # noqa: S101 why: planned only for a kept one
        ctx = self._as(promise.who, promise.kept(self.day))
        keep_promise(ctx, promise_id=self.promises[promise.text])

    def _comment(self, comment: PracticeComment) -> None:
        others = [one.pk for role, one in self.people.items() if role is not comment.who]
        add_comment(
            self._as(comment.who, comment.at(self.day), f"{comment.at(self.day):%d %H:%M}"),
            case_id=self.cases[comment.case],
            text=comment.text,
            mentioned=others if comment.is_for_colleague else (),
        )

    def _save_draft(self, draft: PracticeDraft) -> None:
        at = draft.written(self.day)
        saved: UUID = save_draft(
            self._as(draft.author, at, draft.text[:50] or draft.phone),
            draft=DraftData(text=draft.text, phone=draft.phone, waits_today=draft.waits_today),
        )
        ctx = self._as(draft.author, at)
        if draft.is_handed_over:
            hand_over(ctx, draft_id=saved, holder_id=self.people[SELLER].pk)
        if draft.rejected:
            version = draft_card(self.people[draft.author], saved).version
            reject_draft(ctx, draft_id=saved, version=version, reason=draft.rejected)


def _person(one: tuple[str, str, str, str]) -> PersonData:
    first_name, last_name, role, phone = one
    address = ".".join(plain_text(f"{first_name} {last_name}").split())
    return PersonData(
        first_name=first_name,
        last_name=last_name,
        role=role,
        phone=phone,
        email=f"{address}@example.test",
    )
