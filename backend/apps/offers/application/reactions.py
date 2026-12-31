"""Who hears about what happens to offers (docs/07 §3)."""

from datetime import date
from uuid import UUID

from apps.offers.application.deputies import concerned_by_deputy
from apps.offers.application.events import DEPUTY_SET
from apps.offers.permissions import MODULE
from core.auth.application.people import name_of
from core.domain.clock import Clock
from core.events.domain.recorded import RecordedEvent
from core.events.subscribers import subscriber
from core.notifications.application.inbox import notify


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
