"""Trace of everything that concerns access. Step 0.4 moves it to the event log (docs/16 S14)."""

from enum import StrEnum

from core.auth.models import SecurityEvent, StaffUser
from core.domain.clock import Clock


class SecurityEventType(StrEnum):
    ADDRESS_BLOCKED = "address.blocked"
    LOGIN_FAILED = "login.failed"
    LOGIN_BLOCKED = "login.blocked"
    PASSKEY_ADDED = "passkey.added"
    PASSKEY_REMOVED = "passkey.removed"
    SECOND_FACTOR_ACCEPTED = "second_factor.accepted"
    SECOND_FACTOR_FAILED = "second_factor.failed"
    SECOND_FACTOR_BLOCKED = "second_factor.blocked"
    SECOND_FACTOR_ENROLLED = "second_factor.enrolled"
    RECOVERY_CODES_REPLACED = "recovery_codes.replaced"
    PASSWORD_CHANGED = "password.changed"  # noqa: S105 why: event name  # pragma: allowlist secret


def record_security_event(
    event_type: str,
    *,
    actor: StaffUser | None,
    subject: StaffUser | None,
    clock: Clock,
    **details: object,
) -> None:
    SecurityEvent.objects.create(
        type=event_type, actor=actor, subject=subject, occurred_at=clock.now(), details=details
    )
