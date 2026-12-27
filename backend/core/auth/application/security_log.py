"""Everything that concerns access goes to the event log (docs/05 §1)."""

from enum import StrEnum

from django.db import transaction

from core.auth.models import LoginAddress, StaffUser
from core.domain.clock import Clock
from core.domain.ids import ObjectRef, new_id
from core.events.application.log import record_event
from core.events.domain.actor import Actor, ActorKind
from core.events.registry import EventType, event_types


class SecurityEventType(StrEnum):
    ACCOUNT_DISABLED = "account.disabled"
    ADDRESS_BLOCKED = "address.blocked"
    LOGIN_FAILED = "login.failed"
    LOGIN_BLOCKED = "login.blocked"
    PASSKEY_ADDED = "passkey.added"
    PASSKEY_REMOVED = "passkey.removed"
    SECOND_FACTOR_ACCEPTED = "second_factor.accepted"
    SECOND_FACTOR_FAILED = "second_factor.failed"
    SECOND_FACTOR_BLOCKED = "second_factor.blocked"
    SECOND_FACTOR_ENROLLED = "second_factor.enrolled"
    SECOND_FACTOR_RESET = "second_factor.reset"
    RECOVERY_CODES_REPLACED = "recovery_codes.replaced"
    PASSWORD_CHANGED = "password.changed"  # noqa: S105 why: event name  # pragma: allowlist secret


_FIELDS = {
    SecurityEventType.PASSKEY_ADDED: {"passkey"},
    SecurityEventType.PASSKEY_REMOVED: {"passkey"},
    SecurityEventType.SECOND_FACTOR_ACCEPTED: {"method"},
    SecurityEventType.SECOND_FACTOR_FAILED: {"method"},
    SecurityEventType.SECOND_FACTOR_BLOCKED: {"method"},
}


def register_security_events() -> None:
    for name in SecurityEventType:
        event_types.register(EventType(name, version=1, fields=_FIELDS.get(name, set())))


def record_security_event(
    event_type: str,
    *,
    actor: StaffUser | None,
    subject: StaffUser | None,
    clock: Clock,
    address: str = "",
    **details: object,
) -> None:
    """Without `actor` nobody has logged in yet; `subject` is the account they tried to enter."""
    now = clock.now()
    with transaction.atomic():
        event = record_event(
            event_type,
            actor=Actor.person(actor.pk) if actor else Actor(ActorKind.ANONYMOUS),
            correlation_id=new_id(),
            occurred_at=now,
            subject=ObjectRef("staff_user", subject.pk) if subject else None,
            data=details or None,
        )
        if address:
            LoginAddress.objects.create(event_id=event.pk, address=address, occurred_at=now)
