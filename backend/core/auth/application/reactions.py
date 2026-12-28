"""Owners learn about every change of access, so a thief cannot open doors in silence (docs/21 §3).

The owner who made the change learns too: it may have been somebody else on their account.
"""

from uuid import UUID

from core.auth.application.security_log import SecurityEventType
from core.auth.models import StaffUser
from core.domain.clock import Clock
from core.events.domain.recorded import RecordedEvent
from core.events.subscribers import subscriber
from core.modules.application.events import MODULE_SWITCHED
from core.modules.registry import modules
from core.notifications.application.inbox import notify
from core.permissions.application.switches import ACCESS_CHANGED
from core.permissions.roles import Role

ABOUT_A_PERSON = {
    ACCESS_CHANGED.name: "Zmieniono dostęp",
    SecurityEventType.ACCOUNT_DISABLED.value: "Wyłączono konto",
    SecurityEventType.SECOND_FACTOR_RESET.value: "Wyzerowano drugi składnik logowania",
}


@subscriber("access.tell_owners", events={*ABOUT_A_PERSON, MODULE_SWITCHED.name})
def tell_owners(event: RecordedEvent, clock: Clock) -> None:
    owners = StaffUser.objects.filter(role=Role.OWNER, is_active=True)
    text = f"{_what_happened(event)}. Kto: {_name_of(event.actor.id)}."
    notify(event, recipients=owners, text=text, clock=clock)


def _what_happened(event: RecordedEvent) -> str:
    if event.type == MODULE_SWITCHED.name:
        data = event.payload["data"]
        for_whom = "jednej osoby" if data["person"] else "firmy"
        return f"Zmieniono moduł „{modules.get(str(data['module'])).name}” dla {for_whom}"
    return f"{ABOUT_A_PERSON[event.type]}: {_name_of(event.subject.id if event.subject else None)}"


def _name_of(person: UUID | None) -> str:
    found = StaffUser.objects.filter(pk=person).first() if person else None
    # why: a missing name must not stop a warning.
    return found.full_name if found else "nieznana osoba"
