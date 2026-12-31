from uuid import UUID

from apps.capture.application.dto import AsCase, AsCustomer, AsTask, DraftData
from apps.capture.application.errors import (
    DraftUnchangedError,
    NothingToRemindError,
    OtherPersonError,
)
from apps.capture.application.events import (
    DRAFT_CHANGED,
    DRAFT_FINISHED,
    DRAFT_HANDED_OVER,
    DRAFT_REJECTED,
    DRAFT_REMINDER_DUE,
    DRAFT_REOPENED,
    DRAFT_SAVED,
)
from apps.capture.application.finishing import make
from apps.capture.application.reminders import plan_reminder
from apps.capture.application.writing import (
    close,
    finished_draft,
    finisher,
    moment_of,
    open_draft,
    reason_of,
    require_version,
    save_change,
    written,
)
from apps.capture.domain.draft import DraftState
from apps.capture.models import Draft
from apps.capture.permissions import CAPTURE_USE, DRAFT
from core.actions.application.command import command
from core.actions.application.context import Context
from core.domain.ids import ObjectRef


@command(
    name="capture.save",
    description="Zapisuje szkic: tekst, numer telefonu albo sam znak, że coś było",
    permission=CAPTURE_USE,
    emits=DRAFT_SAVED.name,
    idempotent=True,
    human_only=True,
)
def save_draft(ctx: Context, *, draft: DraftData, author_id: UUID | None = None) -> UUID:
    """The key is the identifier from the device, so a draft sent twice is saved once.

    `author_id` is who wrote it on the device: it may have waited there for a network.
    """
    person = ctx.require_person()
    if author_id not in (None, person.pk):
        raise OtherPersonError
    saved = Draft(
        **written(draft),
        author=person,
        holder=person,
        captured_at=moment_of(ctx, draft.captured_at),
        saved_at=ctx.clock.now(),
    )
    plan_reminder(ctx, saved)
    saved.save()
    ctx.record(
        DRAFT_SAVED.name,
        subject=_ref(saved),
        after={"waits_today": saved.waits_today, "captured_at": saved.captured_at.isoformat()},
    )
    return saved.pk


@command(
    name="capture.change",
    description="Uzupełnia albo poprawia szkic",
    permission=CAPTURE_USE,
    emits=DRAFT_CHANGED.name,
    idempotent=False,
    human_only=True,
)
def change_draft(ctx: Context, *, draft_id: UUID, version: int, draft: DraftData) -> None:
    """`version` is the one the person had on the screen."""
    changing = open_draft(ctx, draft_id)
    require_version(changing, version)
    wanted = written(draft)
    changed = [name for name, value in wanted.items() if getattr(changing, name) != value]
    if not changed:
        raise DraftUnchangedError
    for name in changed:
        setattr(changing, name, wanted[name])
    # why: only a customer who starts to wait brings a reminder; one who stops moves nothing.
    if "waits_today" in changed and changing.waits_today:
        plan_reminder(ctx, changing)
    save_change(changing)
    ctx.record(DRAFT_CHANGED.name, subject=_ref(changing), data={"fields": sorted(changed)})


@command(
    name="capture.hand_over",
    description="Prosi inną osobę o dokończenie szkicu",
    permission=CAPTURE_USE,
    emits=DRAFT_HANDED_OVER.name,
    idempotent=False,
    human_only=True,
)
def hand_over(ctx: Context, *, draft_id: UUID, holder_id: UUID) -> None:
    draft = open_draft(ctx, draft_id)
    previous = draft.holder_id
    if previous == holder_id:
        raise DraftUnchangedError
    draft.holder = finisher(holder_id)
    plan_reminder(ctx, draft)
    save_change(draft)
    ctx.record(
        DRAFT_HANDED_OVER.name,
        subject=_ref(draft),
        before={"holder_id": str(previous)},
        after={"holder_id": str(holder_id)},
    )


@command(
    name="capture.finish",
    description="Dokańcza szkic: zakłada z niego klienta, sprawę albo zadanie",
    permission=CAPTURE_USE,
    emits=DRAFT_FINISHED.name,
    idempotent=True,
    human_only=True,
)
def finish_draft(
    ctx: Context, *, draft_id: UUID, version: int, into: AsCustomer | AsCase | AsTask
) -> UUID:
    """Everything or nothing: a refused case leaves neither a customer nor a closed draft."""
    draft = open_draft(ctx, draft_id)
    require_version(draft, version)
    made = make(ctx, draft, into)
    draft.result_kind, draft.result_id = made.kind, made.id
    close(ctx, draft, DraftState.FINISHED)
    ctx.record(
        DRAFT_FINISHED.name,
        subject=_ref(draft),
        after={"result_kind": made.kind, "result_id": str(made.id)},
    )
    return made.id


@command(
    name="capture.reject",
    description="Odrzuca szkic z podaniem powodu; szkic zostaje w bazie",
    permission=CAPTURE_USE,
    emits=DRAFT_REJECTED.name,
    idempotent=False,
    human_only=True,
)
def reject_draft(ctx: Context, *, draft_id: UUID, version: int, reason: str) -> None:
    """Of the version on the screen: somebody may have just added what makes it worth finishing."""
    draft = open_draft(ctx, draft_id)
    require_version(draft, version)
    draft.reason = reason_of(reason)
    close(ctx, draft, DraftState.REJECTED)
    ctx.record(DRAFT_REJECTED.name, subject=_ref(draft))


@command(
    name="capture.remind",
    description="Przypomina o szkicu, którego nikt jeszcze nie dokończył",
    permission=CAPTURE_USE,
    emits=DRAFT_REMINDER_DUE.name,
    idempotent=False,
    human_only=False,
)
def remind(ctx: Context, *, draft_id: UUID) -> None:
    draft = open_draft(ctx, draft_id)
    if draft.remind_at is None or draft.remind_at > ctx.clock.now():
        raise NothingToRemindError
    draft.remind_at = None
    # why: without a new version, or a person who is just writing would lose the text.
    draft.save(update_fields=["remind_at"])
    ctx.record(
        DRAFT_REMINDER_DUE.name,
        subject=_ref(draft),
        after={"holder_id": str(draft.holder_id), "waits_today": draft.waits_today},
    )


@command(
    name="capture.reopen",
    description="Otwiera szkic z powrotem, gdy cofnięto zadanie, które z niego powstało",
    permission=CAPTURE_USE,
    emits=DRAFT_REOPENED.name,
    idempotent=False,
    human_only=False,
)
def reopen_draft(ctx: Context, *, draft_id: UUID) -> None:
    """What the customer has asked for must not disappear together with the task."""
    draft = finished_draft(ctx, draft_id)
    was = {"result_kind": draft.result_kind, "result_id": str(draft.result_id)}
    draft.state = DraftState.OPEN
    draft.result_kind, draft.result_id = "", None
    draft.closed_at, draft.closed_by = None, None
    save_change(draft)
    ctx.record(DRAFT_REOPENED.name, subject=_ref(draft), before=was)


def _ref(draft: Draft) -> ObjectRef:
    return ObjectRef(DRAFT, draft.pk)
