"""Reminders that nobody has to remember about (docs/06 §3).

An event delivered twice acts once: the key comes from the event (`Context.for_reaction`).
"""

from uuid import UUID

from apps.cases.application.events import CASE_CLOSED
from apps.cases.application.work import case_for_work, people_who_see
from apps.tasks.application.commands import add_task, give_promise
from apps.tasks.application.dto import PromiseData, TaskData, about_case
from apps.tasks.application.events import COMMENT_ADDED
from apps.tasks.application.rules import CALL_AFTER_OFFER, CALL_AFTER_PURCHASE, who_acts_for
from apps.tasks.domain.deadlines import business_days_after, days_after
from apps.tasks.permissions import MODULE, TASKS_EDIT
from core.actions.application.context import Context
from core.auth.application.people import name_of
from core.domain.clock import Clock
from core.events.domain.recorded import RecordedEvent
from core.events.subscribers import subscriber
from core.notifications.application.inbox import notify
from core.settings.application.company import company_calendar
from core.settings.application.queries import value_at

# Declared by the app of offers (step 1.14).
OFFER_SENT = "offer.version.sent"


@subscriber("tasks.call_after_offer", events={OFFER_SENT})
def call_after_offer(event: RecordedEvent, clock: Clock) -> None:
    if event.case_id is None:
        return
    days = value_at(CALL_AFTER_OFFER, event.occurred_at)
    task = TaskData(
        title="Zadzwoń w sprawie oferty",
        assignee_id=who_acts_for(event.case_id),
        due_at=business_days_after(company_calendar(), event.occurred_at, days),
    )
    add_task(_as_rule(event, clock), task=task, about=about_case(event.case_id))


@subscriber("tasks.call_after_purchase", events={CASE_CLOSED.name})
def call_after_purchase(event: RecordedEvent, clock: Clock) -> None:
    if event.case_id is None or event.payload["data"]["outcome"] != "WON":
        return
    days = value_at(CALL_AFTER_PURCHASE, event.occurred_at)
    promise = PromiseData(
        text="Telefon po zakupie: czy wszystko działa",
        promised_by=who_acts_for(event.case_id),
        due_at=days_after(company_calendar(), event.occurred_at, days),
    )
    give_promise(_as_rule(event, clock), promise=promise, about=about_case(event.case_id))


@subscriber("tasks.tell_mentioned", events={COMMENT_ADDED.name})
def tell_mentioned(event: RecordedEvent, clock: Clock) -> None:
    """Only those who see the case: the message leads there."""
    named = event.payload["data"]["mentioned"]
    if event.case_id is None or not isinstance(named, list):
        return
    others = {UUID(str(one)) for one in named} - {event.actor.id}
    number = case_for_work(None, event.case_id).number
    notify(
        event,
        recipients=people_who_see(event.case_id, others),
        text=f"{name_of(event.actor.id)} pisze do Ciebie w sprawie {number}.",
        clock=clock,
        module=MODULE.code,
    )


def _as_rule(event: RecordedEvent, clock: Clock) -> Context:
    return Context.for_reaction(event, granted={TASKS_EDIT}, clock=clock)
