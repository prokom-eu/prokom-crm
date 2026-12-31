"""Who hears about an offer (docs/07 §3). The text names the number and nothing of the customer."""

from datetime import date, datetime
from uuid import UUID

from apps.offers.application.deputies import concerned_by_deputy
from apps.offers.application.events import DEPUTY_SET, VERSION_SENT
from apps.offers.application.work import offer_for_rule
from apps.offers.domain.approval import WithoutReason
from apps.offers.permissions import MODULE
from core.auth.application.people import name_of, owners
from core.calendar.business_calendar import COMPANY_ZONE
from core.domain.clock import Clock
from core.events.domain.recorded import RecordedEvent
from core.events.subscribers import subscriber
from core.notifications.application.inbox import notify

_REASONS = {
    WithoutReason.ON_THE_ROAD: "Szef w trasie",
    WithoutReason.NO_ANSWER: "Nie odbiera",
    WithoutReason.CUSTOMER_WAITS: "Klient czeka",
    WithoutReason.BY_PHONE: "Ustalone telefonicznie",
    # why: these words may name the customer, so they stay with the offer.
    WithoutReason.OTHER: "inny, opisany przy ofercie",
}


@subscriber("offers.tell_sent_without_owner", events={VERSION_SENT.name})
def tell_sent_without_owner(event: RecordedEvent, clock: Clock) -> None:
    said, sender = event.payload.get("data", {}), event.actor.id
    if event.subject is None or sender is None or said.get("approval") != "WITHOUT":
        return
    number = offer_for_rule(event.subject.id).number
    reason = _REASONS[WithoutReason(str(said["reason"]))]
    notify(
        event,
        recipients=owners().exclude(pk=sender),
        text=(
            f"Oferta {number} wyszła bez Twojej zgody: {name_of(sender)}, "
            f"{_moment(event.occurred_at)}. Powód: {reason}."
        ),
        clock=clock,
        module=MODULE.code,
    )


@subscriber("offers.tell_deputy", events={DEPUTY_SET.name})
def tell_deputy(event: RecordedEvent, clock: Clock) -> None:
    """Also whoever has set it: if it was not them, this is the only sign."""
    said = event.payload["data"]
    person_id, last_day = UUID(str(said["person_id"])), date.fromisoformat(str(said["last_day"]))
    text = (
        f"{name_of(person_id)} zatwierdza oferty do {last_day:%d.%m.%Y} włącznie. "
        f"Zastępstwo ustawia: {name_of(event.actor.id)}."
    )
    notify(
        event,
        recipients=concerned_by_deputy(person_id),
        text=text,
        clock=clock,
        module=MODULE.code,
        even_disabled=True,
    )


def _moment(at: datetime) -> str:
    return f"{at.astimezone(COMPANY_ZONE):%d.%m.%Y, %H:%M}"
