"""Steps shared by the actions of this app."""

from datetime import datetime, timedelta
from uuid import UUID

from apps.capture.application.dto import DraftData
from apps.capture.application.errors import (
    DraftChangedError,
    DraftClosedError,
    DraftNotFinishedError,
    DraftTooLongError,
    HolderWithoutAccessError,
    ReasonMissingError,
)
from apps.capture.application.queries import who_can_finish
from apps.capture.domain.draft import DraftState
from apps.capture.models import Draft
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.domain.clock import require_zone
from core.permissions.application.records import RecordDeniedError

LONGEST_TEXT, LONGEST_PHONE, LONGEST_REASON = 5000, 50, 300
_LONGEST_WITHOUT_NETWORK = timedelta(days=60)


def written(draft: DraftData) -> dict[str, object]:
    """Fields of the draft as they are kept. Only the length may stop it."""
    # why: the database does not keep this character, and nobody types it.
    text, phone = (one.replace("\0", "").strip() for one in (draft.text, draft.phone))
    if len(text) > LONGEST_TEXT or len(phone) > LONGEST_PHONE:
        raise DraftTooLongError
    return {"text": text, "phone": phone, "waits_today": draft.waits_today}


def moment_of(ctx: Context, captured_at: datetime | None) -> datetime:
    now = ctx.clock.now()
    if captured_at is None:
        return now
    require_zone(captured_at)
    # why: a phone with a wrong clock must not lose the draft, nor make it look forgotten.
    return captured_at if now - _LONGEST_WITHOUT_NETWORK <= captured_at <= now else now


def open_draft(ctx: Context, draft_id: UUID) -> Draft:
    draft = _locked(ctx, draft_id)
    if draft.state != DraftState.OPEN:
        raise DraftClosedError
    return draft


def finished_draft(ctx: Context, draft_id: UUID) -> Draft:
    draft = _locked(ctx, draft_id)
    if draft.state != DraftState.FINISHED:
        raise DraftNotFinishedError
    return draft


def _locked(ctx: Context, draft_id: UUID) -> Draft:
    """Nobody else changes it until the end of the action."""
    draft = Draft.objects.select_for_update(no_key=True, of=("self",)).filter(pk=draft_id).first()
    if draft is None:
        raise RecordDeniedError
    ctx.require_object(draft)
    return draft


def require_version(draft: Draft, version: int) -> None:
    if draft.version != version:
        raise DraftChangedError


def close(ctx: Context, draft: Draft, state: DraftState) -> None:
    draft.state = state
    draft.closed_at, draft.closed_by = ctx.clock.now(), ctx.require_person()
    save_change(draft)


def save_change(draft: Draft) -> None:
    draft.version += 1
    draft.save()


def finisher(person_id: UUID) -> StaffUser:
    if person_id not in {one.id for one in who_can_finish()}:
        raise HolderWithoutAccessError
    return StaffUser.objects.get(pk=person_id)


def reason_of(text: str) -> str:
    reason = " ".join(text.split())
    # Characters that nobody sees, e.g. a space of no width, are not a reason.
    if not any(one.isprintable() and not one.isspace() for one in reason):
        raise ReasonMissingError
    if len(reason) > LONGEST_REASON:
        raise DraftTooLongError
    return reason
