"""Nobody opens a door in silence (docs/21 §3).

Owners learn about every change of access, and each person about every new way into their own
account. Whoever made the change learns too: it may have been somebody else on their account.
"""

from uuid import UUID

from core.auth.application.people import name_of, owners, person_and_owners_if_owner
from core.auth.application.security_log import SecurityEventType
from core.domain.clock import Clock
from core.events.domain.actor import Actor
from core.events.domain.recorded import RecordedEvent
from core.events.subscribers import subscriber
from core.modules.application.events import MODULE_SWITCHED
from core.modules.registry import UnknownModuleError, modules
from core.notifications.application.inbox import notify
from core.permissions.application.switches import ACCESS_CHANGED
from core.permissions.switches import SwitchKind

TOLD_TO_OWNERS = {
    SecurityEventType.ACCOUNT_DISABLED.value: "Wyłączono konto",
    SecurityEventType.SECOND_FACTOR_RESET.value: "Wyzerowano drugi składnik logowania",
}
TOLD_TO_THE_PERSON = {
    SecurityEventType.PASSWORD_CHANGED.value: "Zmieniono hasło",
    SecurityEventType.PASSKEY_ADDED.value: "Dodano klucz dostępu",
    SecurityEventType.PASSKEY_REMOVED.value: "Usunięto klucz dostępu",
    SecurityEventType.SECOND_FACTOR_ENROLLED.value: "Włączono kod z aplikacji",
    SecurityEventType.RECOVERY_CODES_REPLACED.value: "Wydano nowe kody zapasowe",
}
# Attempts to log in. They change nothing, and there are many of them every day.
QUIET = {
    SecurityEventType.ADDRESS_BLOCKED.value,
    SecurityEventType.LOGIN_FAILED.value,
    SecurityEventType.LOGIN_BLOCKED.value,
    SecurityEventType.SECOND_FACTOR_ACCEPTED.value,
    SecurityEventType.SECOND_FACTOR_FAILED.value,
    SecurityEventType.SECOND_FACTOR_BLOCKED.value,
}

_ACCESS = {True: "Włączono", False: "Wyłączono", None: "Przywrócono z roli"}
_MODULE = {
    True: "Włączono moduł",
    False: "Wyłączono moduł",
    None: "Usunięto przełącznik modułu",
}
_SWITCHES = {
    SwitchKind.LINE: "linię",
    SwitchKind.PURCHASE_PRICES: "ceny zakupu",
    SwitchKind.EXPORT: "eksport danych",
}


@subscriber(
    "access.tell_owners", events={*TOLD_TO_OWNERS, ACCESS_CHANGED.name, MODULE_SWITCHED.name}
)
def tell_owners(event: RecordedEvent, clock: Clock) -> None:
    text = f"{_what_changed(event)}. Kto: {_who(event.actor)}."
    notify(event, recipients=owners(), text=text, clock=clock, even_disabled=True)


@subscriber("access.tell_person", events=set(TOLD_TO_THE_PERSON))
def tell_person(event: RecordedEvent, clock: Clock) -> None:
    if event.subject is None:
        return
    text = f"{TOLD_TO_THE_PERSON[event.type]}: {name_of(event.subject.id)}."
    notify(
        event,
        recipients=person_and_owners_if_owner(event.subject.id),
        text=f"{text} Kto: {_who(event.actor)}.",
        clock=clock,
        even_disabled=True,
    )


def _what_changed(event: RecordedEvent) -> str:
    if event.type == MODULE_SWITCHED.name:
        return _module_change(event)
    whose = name_of(event.subject.id if event.subject else None)
    if event.type == ACCESS_CHANGED.name:
        return f"{_access_change(event)}: {whose}"
    return f"{TOLD_TO_OWNERS[event.type]}: {whose}"


def _access_change(event: RecordedEvent) -> str:
    data = event.payload["data"]
    what = _SWITCHES[SwitchKind(str(data["kind"]))]
    return f"{_ACCESS[_enabled(event)]} {what} {data['target']}".rstrip()


def _module_change(event: RecordedEvent) -> str:
    data = event.payload["data"]
    change = f"{_MODULE[_enabled(event)]} „{_module_name(str(data['module']))}”"
    person = data["person"]
    return f"{change}: {name_of(UUID(str(person)))}" if person else f"{change} dla firmy"


def _enabled(event: RecordedEvent) -> bool | None:
    enabled = event.payload["after"]["enabled"]
    return None if enabled is None else bool(enabled)


def _module_name(code: str) -> str:
    try:
        return modules.get(code).name
    except UnknownModuleError:
        # why: the module may have left the code before the queue got to its event.
        return code


def _who(actor: Actor) -> str:
    if actor.on_behalf_of:
        return f"AI w imieniu: {name_of(actor.on_behalf_of)}"
    return f"automat {actor.automation}" if actor.automation else name_of(actor.id)
