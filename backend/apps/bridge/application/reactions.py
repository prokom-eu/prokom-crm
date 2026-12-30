"""Nobody connects a computer in silence (docs/21 §3)."""

from apps.bridge.application.events import CLIENT_ADDED, TOKEN_ISSUED, TOKEN_WITHDRAWN
from apps.bridge.application.queries import name_of_computer
from core.auth.application.people import name_of, owners
from core.domain.clock import Clock
from core.events.domain.recorded import RecordedEvent
from core.events.subscribers import subscriber
from core.notifications.application.inbox import notify

_WHAT = {
    CLIENT_ADDED.name: "Dodano komputer",
    TOKEN_ISSUED.name: "Wydano token komputerowi",
    TOKEN_WITHDRAWN.name: "Wycofano token komputera",
}


@subscriber("bridge.tell_owners", events=set(_WHAT))
def tell_owners(event: RecordedEvent, clock: Clock) -> None:
    computer = name_of_computer(event.subject.id if event.subject else None)
    text = f"{_WHAT[event.type]} „{computer}”. Kto: {name_of(event.actor.id)}."
    notify(event, recipients=owners(), text=text, clock=clock, even_disabled=True)
