"""Whom and with what we have to help today (docs/06 §5)."""

from dataclasses import dataclass, replace
from datetime import datetime, time, timedelta
from uuid import UUID

from apps.capture.application.day import waiting_drafts
from apps.cases.application.day import CaseOfDay, cases_left_alone, day_cases
from apps.cases.application.kinds import CaseKind
from apps.customers.application.work import phones_of
from apps.tasks.application.day import day_work
from apps.today.application.dto import (
    CaseOfItem,
    Day,
    Item,
    ItemKind,
    LeftCase,
    Reaction,
    Thing,
)
from apps.today.application.things import done_today, of_case, of_draft, of_promise, of_task
from apps.today.domain.urgency import Waiting, What, most_urgent, place
from apps.today.permissions import TODAY_OVERSEE, TODAY_VIEW
from core.auth.models import StaffUser
from core.calendar.business_calendar import COMPANY_ZONE, BusinessCalendar, company_day
from core.permissions.application.access import require_permission
from core.permissions.application.team import PossibleOwner, people_who
from core.settings.application.company import company_calendar


@dataclass(frozen=True, slots=True)
class _Clock:
    now: datetime
    calendar: BusinessCalendar

    @property
    def today(self) -> datetime:
        return self._midnight_after(0)

    @property
    def after_tomorrow(self) -> datetime:
        """The end of the next business day: later terms are not for this screen."""
        next_one = self.calendar.add_business_days(company_day(self.now), 1)
        return self._midnight_after((next_one - company_day(self.now)).days + 1)

    def _midnight_after(self, days: int) -> datetime:
        day = company_day(self.now) + timedelta(days=days)
        return datetime.combine(day, time(), COMPANY_ZONE)


def my_day(user: StaffUser, *, now: datetime) -> Day:
    """Also the cases that nobody has taken: whoever comes first helps the customer."""
    require_permission(user, TODAY_VIEW)
    return _day(user, now, person_id=user.pk, with_free=True)


def day_of(user: StaffUser, person_id: UUID, *, now: datetime) -> Day:
    require_permission(user, TODAY_OVERSEE)
    return _day(user, now, person_id=person_id, with_free=False)


def day_of_company(user: StaffUser, *, now: datetime) -> Day:
    require_permission(user, TODAY_OVERSEE)
    left = tuple(
        LeftCase(
            case=CaseOfItem(id=one.id, number=one.number, title=one.title),
            owner_name=one.owner_name,
        )
        for one in cases_left_alone(user)
    )
    return replace(_day(user, now, person_id=None, with_free=True), left_alone=left)


def people_of_the_day(user: StaffUser) -> list[PossibleOwner]:
    """Whose day the owner of the system may open."""
    require_permission(user, TODAY_OVERSEE)
    return people_who(TODAY_VIEW)


def _day(user: StaffUser, now: datetime, *, person_id: UUID | None, with_free: bool) -> Day:
    clock = _Clock(now, company_calendar())
    until, since = clock.after_tomorrow, clock.today
    cases = day_cases(user, person_id=person_id, with_free=with_free, until=until, since=since)
    work = day_work(user, person_id=person_id, until=until, since=since)
    drafts = waiting_drafts(user, person_id=person_id)
    found = [
        *(_item(clock, of_case(one), _why_a_case_waits(one)) for one in cases.waiting),
        *(_item(clock, of_task(one), [Waiting(What.TERM, one.due_at)]) for one in work.tasks),
        *(_item(clock, of_promise(one), [Waiting(What.TERM, one.due_at)]) for one in work.promises),
        *(_item(clock, of_draft(one), [Waiting(What.DRAFT, one.captured_at)]) for one in drafts),
    ]
    in_order = [item for _, item in sorted(filter(None, found), key=lambda pair: pair[0])]
    return Day(
        items=_with_phones(user, in_order),
        reaction=_reaction(in_order),
        done=tuple(done_today(cases, work)),
        left_alone=(),
        has_more=cases.has_more or work.has_more,
    )


type _Place = tuple[float, datetime, UUID]


def _item(clock: _Clock, thing: Thing, reasons: list[Waiting]) -> tuple[_Place, Item] | None:
    found = most_urgent(reasons, now=clock.now, calendar=clock.calendar)
    if found is None:
        return None
    waiting, urgency = found
    item = Item(
        thing=thing,
        situation=urgency.situation,
        until=waiting.until,
        needs_reaction=_needs_reaction(thing.kind, reasons, clock.now),
    )
    return (*place(urgency, waiting.until), thing.id), item


def _needs_reaction(kind: ItemKind, reasons: list[Waiting], now: datetime) -> bool:
    """A customer has waited too long. A late task or step of our own is not that."""
    late = [one.what for one in reasons if one.until <= now]
    return (kind is ItemKind.PROMISE and bool(late)) or any(what is not What.TERM for what in late)


def _why_a_case_waits(case: CaseOfDay) -> list[Waiting]:
    reasons = [Waiting(What.TERM, case.next_step_at)] if case.next_step_at else []
    if case.answered_at:
        return reasons
    is_fault = case.kind is CaseKind.REQUEST
    what = What.ANSWER_TO_FAULT if is_fault else What.ANSWER
    # The first of two equal reasons counts, and the customer comes before our own step.
    return [Waiting(what, case.answer_by, case.reported_at), *reasons]


def _with_phones(user: StaffUser, items: list[Item]) -> tuple[Item, ...]:
    phones = phones_of(user, {one.thing.customer.id for one in items if one.thing.customer})
    return tuple(
        replace(one, thing=replace(one.thing, phone=phones.get(one.thing.customer.id, "")))
        if one.thing.customer
        else one
        for one in items
    )


def _reaction(items: list[Item]) -> Reaction:
    kinds = [one.thing.kind for one in items if one.needs_reaction]
    return Reaction(
        answers=kinds.count(ItemKind.CASE),
        promises=kinds.count(ItemKind.PROMISE),
        drafts=kinds.count(ItemKind.DRAFT),
    )
