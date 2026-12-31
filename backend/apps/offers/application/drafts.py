"""Every way of writing an offer begins and ends here, so none of them misses a step."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from uuid import UUID

from apps.cases.application.work import CaseForWork
from apps.offers.application.approvals import undo_approval
from apps.offers.application.changes import Content, changes_between, content_of, own_values
from apps.offers.application.content import BuiltVariant
from apps.offers.application.writing import (
    draft_of,
    open_case,
    save_change,
    save_content,
    saved_content,
)
from apps.offers.domain.approval import Change
from apps.offers.models import Offer, OfferLine, OfferVersion
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.calendar.business_calendar import company_day
from core.domain.lines import BusinessLine


@dataclass(frozen=True, slots=True)
class Draft:
    offer: Offer
    version: OfferVersion
    case: CaseForWork
    person: StaffUser
    now: datetime
    saved: list[BuiltVariant]
    # What was there before: the objects above change while somebody writes.
    before: Content
    lines_before: dict[UUID, dict[str, Any]]

    @property
    def day(self) -> date:
        return company_day(self.now)

    @property
    def line(self) -> BusinessLine:
        return BusinessLine(self.offer.line)


def open_draft(ctx: Context, offer: Offer) -> Draft:
    """`offer` is locked, so what is read here stays until the end of the action."""
    person, now = ctx.require_person(), ctx.clock.now()
    version = draft_of(offer, person, company_day(now))
    saved = saved_content(version)
    return Draft(
        offer=offer,
        version=version,
        case=open_case(person, offer.case_id),
        person=person,
        now=now,
        saved=saved,
        before=content_of(version, saved),
        lines_before={line.pk: own_values(line) for line in _lines(saved)},
    )


def save_draft(
    draft: Draft, variants: Sequence[BuiltVariant], *, also: Sequence[Change] = ()
) -> dict[str, object]:
    """Returns what the event has to say about an approval that this has undone."""
    for line in _lines(variants):
        old = draft.lines_before.get(line.pk)
        if old is not None and old != own_values(line):
            line.version += 1
    save_content(draft.version, variants)
    changed = [*changes_between(draft.before, content_of(draft.version, variants)), *also]
    undone = undo_approval(draft.offer, draft.version, changed, draft.person, draft.now)
    save_change(draft.offer)
    return {"undone": changed, "approved_by": str(undone.decided_by_id)} if undone else {}


def _lines(variants: Sequence[BuiltVariant]) -> list[OfferLine]:
    return [line for one in variants for line in one.lines]
