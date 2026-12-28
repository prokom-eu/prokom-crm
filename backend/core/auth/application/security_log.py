"""Everything that concerns access goes to the event log (docs/05 §1)."""

from collections.abc import Set
from enum import StrEnum
from uuid import UUID

from django.db import transaction

from core.auth.models import LoginAddress, StaffUser
from core.dataclass.classes import DataClass
from core.domain.clock import Clock
from core.domain.ids import ObjectRef, new_id
from core.events.application.log import Fields, record_event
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
    SecurityEventType.ADDRESS_BLOCKED: {"session_of"},
    SecurityEventType.LOGIN_FAILED: {"session_of"},
    SecurityEventType.LOGIN_BLOCKED: {"session_of"},
    SecurityEventType.PASSKEY_ADDED: {"passkey"},
    SecurityEventType.PASSKEY_REMOVED: {"passkey"},
    SecurityEventType.SECOND_FACTOR_ACCEPTED: {"method", "session_of"},
    SecurityEventType.SECOND_FACTOR_FAILED: {"method", "session_of"},
    SecurityEventType.SECOND_FACTOR_BLOCKED: {"method", "session_of"},
}


def security_event(name: str, fields: Set[str]) -> EventType:
    """Who has access and who tried to get in: an AI model has no business with it."""
    secret = DataClass.NEVER_FOR_AI
    return EventType(name, version=1, fields=dict.fromkeys(fields, secret), data_class=secret)


def register_security_events() -> None:
    for name in SecurityEventType:
        event_types.register(security_event(name, _FIELDS.get(name, set())))


def record_security_event(  # noqa: PLR0913 why: one row of the log, every part of it named
    event_type: str,
    *,
    actor: StaffUser | None,
    subject: StaffUser | None,
    clock: Clock,
    address: str = "",
    correlation_id: UUID | None = None,
    before: Fields | None = None,
    after: Fields | None = None,
    **details: object,
) -> None:
    """Without `actor` nobody has proved who they are, also when a session is already open.

    `subject` is then the account they tried to enter, and `session_of` the account whose session
    was open at that moment: empty for an attempt from outside.
    """
    now = clock.now()
    with transaction.atomic():
        event = record_event(
            event_type,
            actor=Actor.person(actor.pk) if actor else Actor(ActorKind.ANONYMOUS),
            correlation_id=correlation_id or new_id(),
            occurred_at=now,
            subject=ObjectRef("staff_user", subject.pk) if subject else None,
            before=before,
            after=after,
            data=details or None,
        )
        if address:
            LoginAddress.objects.create(event_id=event.pk, address=address, occurred_at=now)
