"""Two steps of logging in. The first one gives no access to anything (docs/05 §1)."""

from collections.abc import Callable, Mapping
from enum import StrEnum
from functools import partial
from typing import Any

from django.db import transaction

from core.auth.application.passkeys import Challenge, passkey_matches
from core.auth.application.passwords import password_matches
from core.auth.application.recovery_codes import recovery_code_matches
from core.auth.application.security_log import SecurityEventType, record_security_event
from core.auth.application.throttling import (
    ACCOUNT_LIMIT,
    ADDRESS_LIMIT,
    Scope,
    forget_attempts,
    reserve_attempt,
)
from core.auth.application.totp import has_second_factor, totp_matches
from core.auth.domain.attempts import network_of
from core.auth.models import Passkey, StaffUser
from core.domain.clock import Clock
from core.domain.errors import DomainError


class InvalidCredentialsError(DomainError, code="invalid_credentials"):
    """The same for a wrong password, an unknown address and a disabled account."""


class InvalidSecondFactorError(DomainError, code="invalid_second_factor"):
    pass


class SecondFactor(StrEnum):
    TOTP = "totp"
    RECOVERY_CODE = "recovery_code"
    PASSKEY = "passkey"


_CHECKS: dict[SecondFactor, Callable[..., bool]] = {
    SecondFactor.TOTP: totp_matches,
    SecondFactor.RECOVERY_CODE: recovery_code_matches,
}


def normalised_email(email: str) -> str:
    return email.strip().lower()


def check_password(email: str, password: str, *, address: str, clock: Clock) -> StaffUser:
    email = normalised_email(email)
    if reserve_attempt(Scope.ADDRESS, network_of(address), ADDRESS_LIMIT, clock=clock):
        record_security_event(
            SecurityEventType.ADDRESS_BLOCKED,
            actor=None,
            subject=None,
            clock=clock,
            address=address,
        )
    is_last = reserve_attempt(Scope.ACCOUNT, email, ACCOUNT_LIMIT, clock=clock)
    user = StaffUser.objects.filter(email=email).first()
    matches = password_matches(user, password)
    if user is None or not matches:
        event = SecurityEventType.LOGIN_BLOCKED if is_last else SecurityEventType.LOGIN_FAILED
        record_security_event(event, actor=None, subject=user, clock=clock, address=address)
        raise InvalidCredentialsError
    forget_attempts(Scope.ACCOUNT, email)
    return user


def second_factors_of(user: StaffUser) -> list[SecondFactor]:
    """What this person can use. Empty means that the first login has to enroll a phone."""
    if not has_second_factor(user):
        return []
    has_passkey = Passkey.objects.filter(user=user).exists()
    return [
        SecondFactor.TOTP,
        SecondFactor.RECOVERY_CODE,
        *([SecondFactor.PASSKEY] if has_passkey else []),
    ]


def check_second_factor(user: StaffUser, method: SecondFactor, code: str, *, clock: Clock) -> None:
    _attempt(user, method, partial(_CHECKS[method], user, code, clock=clock), clock=clock)


def check_passkey(
    user: StaffUser, challenge: Challenge | None, answer: Mapping[str, Any], *, clock: Clock
) -> None:
    matches = partial(passkey_matches, user, challenge, answer)
    _attempt(user, SecondFactor.PASSKEY, matches, clock=clock)


def _attempt(
    user: StaffUser, method: SecondFactor, matches: Callable[[], bool], *, clock: Clock
) -> None:
    is_last = reserve_attempt(Scope.SECOND_FACTOR, str(user.pk), ACCOUNT_LIMIT, clock=clock)
    # why: one transaction, so a used code never disappears without a trace of who used it.
    with transaction.atomic():
        if user.is_active and matches():
            forget_attempts(Scope.SECOND_FACTOR, str(user.pk))
            accepted = SecurityEventType.SECOND_FACTOR_ACCEPTED
            record_security_event(accepted, actor=user, subject=user, clock=clock, method=method)
            return
    refused = (
        SecurityEventType.SECOND_FACTOR_BLOCKED
        if is_last
        else SecurityEventType.SECOND_FACTOR_FAILED
    )
    record_security_event(refused, actor=None, subject=user, clock=clock, method=method)
    raise InvalidSecondFactorError
