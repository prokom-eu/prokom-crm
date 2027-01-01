"""The authenticator application: enrolling it and checking its codes."""

from dataclasses import dataclass

import pyotp
from django.db import transaction

from core.auth.application.encryption import decrypt, encrypt
from core.auth.application.locking import lock_as_seen
from core.auth.application.recovery_codes import replace_recovery_codes
from core.auth.application.security_log import SecurityEventType, record_security_event
from core.auth.domain.totp import matching_step
from core.auth.models import Passkey, StaffUser, TotpDevice
from core.domain.clock import Clock
from core.domain.errors import DomainError
from core.domain.ids import new_id

ISSUER = "PRO-KOM System"
# why: never changes, or every saved secret stops opening.
_PURPOSE = "core.auth.totp"


class SecondFactorExistsError(DomainError, code="second_factor_exists"):
    """A thief of the password must not replace the device of the owner of the account."""


class InvalidCodeError(DomainError, code="invalid_code"):
    pass


@dataclass(frozen=True, slots=True)
class Enrollment:
    secret: str
    uri: str


def has_second_factor(user: StaffUser) -> bool:
    has_device = TotpDevice.objects.filter(user=user, confirmed_at__isnull=False).exists()
    return has_device or Passkey.objects.filter(user=user).exists()


@transaction.atomic
def begin_enrollment(user: StaffUser) -> Enrollment:
    """Prepares a new secret; an earlier unconfirmed one stops being valid."""
    _lock_account_without_second_factor(user)
    secret = pyotp.random_base32()
    sealed = encrypt(secret, purpose=_PURPOSE)
    TotpDevice.objects.update_or_create(user=user, defaults={"encrypted_secret": sealed})
    uri = pyotp.TOTP(secret).provisioning_uri(name=user.email, issuer_name=ISSUER)
    return Enrollment(secret, uri)


@transaction.atomic
def confirm_enrollment(user: StaffUser, code: str, *, clock: Clock) -> list[str]:
    """Turns the device on and returns recovery codes, which are never shown again."""
    _lock_account_without_second_factor(user)
    device = TotpDevice.objects.filter(user=user).first()
    step = _step_of(device, code, clock)
    if not device or not step:
        raise InvalidCodeError
    device.confirmed_at = clock.now()
    device.last_used_step = step
    device.save()
    correlation_id = new_id()
    record_security_event(
        SecurityEventType.SECOND_FACTOR_ENROLLED,
        actor=user,
        subject=user,
        clock=clock,
        correlation_id=correlation_id,
    )
    return replace_recovery_codes(user, clock=clock, correlation_id=correlation_id)


def totp_matches(user: StaffUser, code: str, *, clock: Clock) -> bool:
    device = TotpDevice.objects.filter(user=user, confirmed_at__isnull=False).first()
    step = _step_of(device, code, clock)
    if not step:
        return False
    # why: one conditional write, so of two parallel requests with the same code only one wins.
    unused = TotpDevice.objects.filter(user=user, last_used_step__lt=step)
    return unused.update(last_used_step=step) == 1


def _step_of(device: TotpDevice | None, code: str, clock: Clock) -> int | None:
    secret = decrypt(device.encrypted_secret, purpose=_PURPOSE) if device else None
    return matching_step(secret, code, clock.now()) if secret else None


def _lock_account_without_second_factor(user: StaffUser) -> None:
    lock_as_seen(user)
    if has_second_factor(user):
        raise SecondFactorExistsError
