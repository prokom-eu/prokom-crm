from uuid import UUID

from apps.capture.application.commands import reopen_draft
from apps.capture.application.events import DRAFT_HANDED_OVER, DRAFT_REMINDER_DUE
from apps.capture.application.queries import draft_that_became, who_still_holds
from apps.capture.permissions import CAPTURE_USE, MODULE
from apps.tasks.application.events import TASK_WITHDRAWN
from core.actions.application.context import Context
from core.auth.application.people import name_of
from core.domain.clock import Clock
from core.events.domain.recorded import RecordedEvent
from core.events.subscribers import subscriber
from core.notifications.application.inbox import notify


@subscriber("capture.tell_new_holder", events={DRAFT_HANDED_OVER.name})
def tell_new_holder(event: RecordedEvent, clock: Clock) -> None:
    """Without a word about the customer: the message stays also after the draft goes further."""
    holder = UUID(str(event.payload["after"]["holder_id"]))
    if event.subject is None or holder == event.actor.id:
        return
    notify(
        event,
        recipients=who_still_holds(event.subject.id, holder),
        text=f"{name_of(event.actor.id)} prosi Cię o dokończenie szkicu.",
        clock=clock,
        module=MODULE.code,
    )


@subscriber("capture.remind_holder", events={DRAFT_REMINDER_DUE.name})
def remind_holder(event: RecordedEvent, clock: Clock) -> None:
    due = event.payload["after"]
    if event.subject is None:
        return
    notify(
        event,
        recipients=who_still_holds(event.subject.id, UUID(str(due["holder_id"]))),
        text="Klient czeka dziś: dokończ szkic."
        if due["waits_today"]
        else "Masz szkic do dokończenia.",
        clock=clock,
        module=MODULE.code,
    )


@subscriber("capture.reopen_after_withdrawal", events={TASK_WITHDRAWN.name})
def reopen_after_withdrawal(event: RecordedEvent, clock: Clock) -> None:
    # An event delivered again finds nothing: an open draft has not become anything.
    if event.subject is None or (draft_id := draft_that_became(event.subject)) is None:
        return
    ctx = Context.for_reaction(event, granted={CAPTURE_USE}, clock=clock)
    reopen_draft(ctx, draft_id=draft_id)
