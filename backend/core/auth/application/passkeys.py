"""Passkeys (WebAuthn). The key answers only on the page of the panel, so phishing gets nothing."""

from collections.abc import Mapping
from typing import Any
from urllib.parse import urlsplit
from uuid import UUID

from django.conf import settings
from django.db import transaction
from fido2.server import Fido2Server, reject_cross_origin
from fido2.webauthn import (
    AttestedCredentialData,
    AuthenticationResponse,
    PublicKeyCredentialRpEntity,
    PublicKeyCredentialUserEntity,
    UserVerificationRequirement,
)

from core.auth.application.security_log import SecurityEventType, record_security_event
from core.auth.models import Passkey, StaffUser
from core.domain.clock import Clock
from core.domain.errors import DomainError
from core.permissions.application.records import RecordDeniedError

SYSTEM_NAME = "PRO-KOM System"
# What the library raises for an answer that is wrong or makes no sense.
BAD_ANSWER = (ValueError, KeyError, TypeError, AttributeError, IndexError)

# State of one question to a key: it is asked once and answered once.
type Challenge = dict[str, Any]
# What the browser passes to `navigator.credentials`.
type Options = dict[str, Any]


class InvalidPasskeyError(DomainError, code="invalid_passkey"):
    pass


def begin_adding(user: StaffUser) -> tuple[Options, Challenge]:
    person = PublicKeyCredentialUserEntity(
        id=user.pk.bytes, name=user.email, display_name=user.full_name
    )
    options, state = _server().register_begin(
        person,
        credentials=_credentials(user),
        user_verification=UserVerificationRequirement.REQUIRED,
    )
    return dict(options), state


@transaction.atomic
def add_passkey(
    user: StaffUser,
    name: str,
    challenge: Challenge | None,
    answer: Mapping[str, Any],
    *,
    clock: Clock,
) -> Passkey:
    if challenge is None:
        raise InvalidPasskeyError
    try:
        data = _server().register_complete(challenge, answer)
    except BAD_ANSWER as error:
        raise InvalidPasskeyError from error
    credential = data.credential_data
    if credential is None:
        raise InvalidPasskeyError
    passkey, is_new = Passkey.objects.get_or_create(
        credential_id=credential.credential_id,
        defaults={
            "user": user,
            "name": name,
            "credential_data": bytes(credential),
            "sign_count": data.counter,
            "created_at": clock.now(),
        },
    )
    if not is_new:
        raise InvalidPasskeyError
    record_security_event(
        SecurityEventType.PASSKEY_ADDED,
        actor=user,
        subject=user,
        clock=clock,
        passkey=str(passkey.pk),
    )
    return passkey


@transaction.atomic
def remove_passkey(user: StaffUser, pk: UUID, *, clock: Clock) -> None:
    removed, _ = Passkey.objects.filter(user=user, pk=pk).delete()
    if not removed:
        raise RecordDeniedError
    record_security_event(
        SecurityEventType.PASSKEY_REMOVED, actor=user, subject=user, clock=clock, passkey=str(pk)
    )


def begin_check(user: StaffUser) -> tuple[Options, Challenge]:
    options, state = _server().authenticate_begin(
        _credentials(user), user_verification=UserVerificationRequirement.REQUIRED
    )
    return dict(options), state


def passkey_matches(
    user: StaffUser, challenge: Challenge | None, answer: Mapping[str, Any]
) -> bool:
    if challenge is None:
        return False
    try:
        credential = _server().authenticate_complete(challenge, _credentials(user), answer)
        count = AuthenticationResponse.from_dict(answer).response.authenticator_data.counter
    except BAD_ANSWER:
        return False
    return _counter_moved_forward(user, credential.credential_id, count)


def _counter_moved_forward(user: StaffUser, credential_id: bytes, count: int) -> bool:
    passkey = Passkey.objects.filter(user=user, credential_id=credential_id)
    if count == 0:
        # Passkeys synchronised between devices do not count; then the saved value is zero too.
        return passkey.filter(sign_count=0).exists()
    # why: one conditional write, so of two parallel requests with the same answer only one wins.
    return passkey.filter(sign_count__lt=count).update(sign_count=count) == 1


def _credentials(user: StaffUser) -> list[AttestedCredentialData]:
    saved = Passkey.objects.filter(user=user).values_list("credential_data", flat=True)
    return [AttestedCredentialData(bytes(data)) for data in saved]


def _server() -> Fido2Server:
    host = urlsplit(settings.PANEL_ORIGIN).hostname
    return Fido2Server(
        PublicKeyCredentialRpEntity(id=host, name=SYSTEM_NAME),
        verify_origin=lambda origin: origin == settings.PANEL_ORIGIN,
        verify_top_origin=reject_cross_origin,
    )
