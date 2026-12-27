"""One-time codes for the day the phone is lost."""

import secrets
from string import ascii_uppercase, digits
from uuid import UUID

from django.contrib.auth.hashers import check_password, make_password
from django.db import transaction

from core.auth.application.locking import lock_as_seen
from core.auth.application.security_log import SecurityEventType, record_security_event
from core.auth.models import RecoveryCode, StaffUser
from core.domain.clock import Clock

CODES = 10
GROUPS = 3
GROUP_LENGTH = 4
# Without 0, 1, I and O, which look alike on paper.
ALPHABET = "".join(sorted({*digits, *ascii_uppercase} - {"0", "1", "I", "O"}))


@transaction.atomic
def replace_recovery_codes(
    user: StaffUser, *, clock: Clock, correlation_id: UUID | None = None
) -> list[str]:
    """New codes cancel the old ones. They are returned once; the database keeps only hashes."""
    lock_as_seen(user)
    codes = [_new_code() for _ in range(CODES)]
    RecoveryCode.objects.filter(user=user).delete()
    RecoveryCode.objects.bulk_create(
        RecoveryCode(user=user, code_hash=make_password(_plain(code))) for code in codes
    )
    record_security_event(
        SecurityEventType.RECOVERY_CODES_REPLACED,
        actor=user,
        subject=user,
        clock=clock,
        correlation_id=correlation_id,
    )
    return codes


def recovery_code_matches(user: StaffUser, code: str, *, clock: Clock) -> bool:
    plain = _plain(code)
    if len(plain) != GROUPS * GROUP_LENGTH:
        return False
    for stored in RecoveryCode.objects.filter(user=user, used_at__isnull=True):
        if check_password(plain, stored.code_hash):
            # why: one conditional write, so of two parallel requests only one wins.
            unused = RecoveryCode.objects.filter(pk=stored.pk, used_at__isnull=True)
            return unused.update(used_at=clock.now()) == 1
    return False


def _new_code() -> str:
    groups = ("".join(secrets.choice(ALPHABET) for _ in range(GROUP_LENGTH)) for _ in range(GROUPS))
    return "-".join(groups)


def _plain(code: str) -> str:
    return "".join(code.replace("-", " ").split()).upper()
