from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction

from config import container
from core.auth.application.locking import lock_as_seen
from core.auth.application.security_log import SecurityEventType, record_security_event
from core.auth.models import StaffUser
from core.domain.clock import Clock
from core.domain.errors import DomainError


class WeakPasswordError(DomainError, code="weak_password"):
    """Carries `reasons`: codes of the broken rules."""


def password_matches(user: StaffUser | None, password: str) -> bool:
    """Does the same work for an unknown account, so the time of the answer reveals nothing."""
    if user is None:
        make_password(password)
        return False
    seen = user.password

    def save_with_current_settings(raw_password: str) -> None:
        # why: `user.check_password` would save it even over a password changed in the meantime.
        renewed = make_password(raw_password)
        if StaffUser.objects.filter(pk=user.pk, password=seen).update(password=renewed):
            user.password = renewed

    return check_password(password, seen, save_with_current_settings) and user.is_active


def require_strong_password(user: StaffUser, password: str) -> None:
    try:
        validate_password(password, user)
    except ValidationError as error:
        raise WeakPasswordError(reasons=[item.code for item in error.error_list]) from error
    if container.breached_passwords().contains(password):
        raise WeakPasswordError(reasons=["password_breached"])


def set_password(user: StaffUser, password: str, *, actor: StaffUser, clock: Clock) -> None:
    """Ends every session of this person, also the one that changes the password."""
    require_strong_password(user, password)
    with transaction.atomic():
        # why: after the question about breaches, which may take seconds.
        lock_as_seen(user)
        user.set_password(password)
        user.session_version += 1
        user.save(update_fields=["password", "session_version"])
        record_security_event(
            SecurityEventType.PASSWORD_CHANGED, actor=actor, subject=user, clock=clock
        )
