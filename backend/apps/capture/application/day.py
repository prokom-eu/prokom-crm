"""What the screen of the day asks this app about (docs/06 §5)."""

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from apps.capture.domain.draft import DraftState
from apps.capture.models import Draft
from apps.capture.permissions import CAPTURE_USE, MODULE
from core.auth.models import StaffUser
from core.modules.application.queries import is_on
from core.permissions.application.access import has_permission
from core.permissions.application.records import visible

MOST = 100


@dataclass(frozen=True, slots=True, kw_only=True)
class WaitingDraft:
    id: UUID
    text: str = field(repr=False)
    phone: str = field(repr=False)
    captured_at: datetime
    holder_id: UUID
    holder_name: str = field(repr=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class WaitingDrafts:
    drafts: tuple[WaitingDraft, ...] = ()
    has_more: bool = False


def waiting_drafts(user: StaffUser, *, person_id: UUID | None) -> WaitingDrafts:
    """With the note "klient czeka dziś", also from an earlier day: nobody has called back."""
    if not is_on(MODULE.code, user) or not has_permission(user, CAPTURE_USE):
        return WaitingDrafts()
    drafts = Draft.objects.filter(state=DraftState.OPEN, waits_today=True)
    if person_id:
        drafts = drafts.filter(holder=person_id)
    in_order = visible(user, drafts.select_related("holder")).order_by("captured_at", "id")
    read = in_order[: MOST + 1]
    rows = tuple(
        WaitingDraft(
            id=one.pk,
            text=one.text,
            phone=one.phone,
            captured_at=one.captured_at,
            holder_id=one.holder_id,
            holder_name=one.holder.full_name,
        )
        for one in read
    )
    return WaitingDrafts(drafts=rows[:MOST], has_more=len(rows) > MOST)
