"""What the session cookie stands for: a person who gave the password, or one who is logged in.

Only the second one opens anything. Every limit of time of the session lives here (docs/05 §1).
"""

from datetime import datetime, timedelta
from typing import Any

from django.contrib.auth import get_user, login
from django.contrib.auth.backends import BaseBackend
from django.http import HttpRequest
from django.utils.crypto import constant_time_compare

from core.auth.application.session_time import idle_time
from core.auth.models import StaffUser
from core.calendar.clock import SystemClock
from core.domain.errors import DomainError

PASSWORD_GIVEN = "password_given"  # noqa: S105 why: a key of the session  # pragma: allowlist secret
LOGGED_IN_AT = "logged_in_at"
CONFIRMED_AT = "confirmed_at"
PROLONGED_AT = "prolonged_at"
CHALLENGES = "passkey_challenges"

LOGIN_TIME = timedelta(minutes=10)
WORKING_DAY = timedelta(hours=12)
CONFIRMATION_TIME = timedelta(minutes=10)
CHALLENGE_TIME = timedelta(minutes=5)
# why: saving the session with every request would let parallel requests overwrite each other.
PROLONG_EVERY = timedelta(minutes=1)
# why: the page server asks on behalf of a person, but the browser never sees that answer, so it
# would not learn the new time. A forged header can only make somebody's own session shorter.
DO_NOT_PROLONG = ("X-Session-Prolong", "no")

clock = SystemClock()


class ConfirmationRequiredError(DomainError, code="confirmation_required"):
    """A sensitive action needs the second factor given a moment ago."""


class StaffBackend(BaseBackend):
    """Loads the person of a session. It cannot log anybody in: that takes two steps."""

    def get_user(self, user_id: Any) -> StaffUser | None:
        return StaffUser.objects.filter(pk=user_id, is_active=True).first()


def remember_password_given(request: HttpRequest, user: StaffUser) -> None:
    """The first step. Ends the previous session, also one of another person."""
    request.session.flush()
    request.session[PASSWORD_GIVEN] = {
        "user": str(user.pk),
        "version": user.get_session_auth_hash(),
        "at": _now(),
    }


def person_after_password(request: HttpRequest) -> StaffUser | None:
    step = request.session.get(PASSWORD_GIVEN)
    if step is None or not _is_fresh(step["at"], LOGIN_TIME):
        return None
    user = StaffUser.objects.filter(pk=step["user"], is_active=True).first()
    # why: a changed password or a reset ends also the logins that have only begun.
    if user and constant_time_compare(step["version"], user.get_session_auth_hash()):
        return user
    return None


def start_session(request: HttpRequest, user: StaffUser) -> None:
    """The second step is done. The identifier of the session changes."""
    limit = idle_time()
    request.session.flush()
    login(request, user)
    request.session[LOGGED_IN_AT] = _now()
    _prolong(request, limit)
    confirm_identity(request)


def logged_in_person(request: HttpRequest) -> StaffUser | None:
    user = get_user(request)
    if not isinstance(user, StaffUser):
        return None
    if not _is_fresh(request.session.get(LOGGED_IN_AT), WORKING_DAY):
        request.session.flush()
        return None
    if not _is_fresh(request.session.get(PROLONGED_AT), PROLONG_EVERY):
        limit = idle_time()
        # why: the cookie keeps the limit from its last save, and the owner may have shortened it.
        if not _is_fresh(request.session.get(PROLONGED_AT), limit):
            request.session.flush()
            return None
        header, no = DO_NOT_PROLONG
        if request.headers.get(header) != no:
            _prolong(request, limit)
    return user


def _prolong(request: HttpRequest, limit: timedelta) -> None:
    request.session[PROLONGED_AT] = _now()
    request.session.set_expiry(limit)


def confirm_identity(request: HttpRequest) -> None:
    request.session[CONFIRMED_AT] = _now()


def require_confirmation(request: HttpRequest) -> None:
    if not _is_fresh(request.session.get(CONFIRMED_AT), CONFIRMATION_TIME):
        raise ConfirmationRequiredError


def keep_challenge(request: HttpRequest, purpose: str, challenge: dict[str, Any]) -> None:
    request.session[CHALLENGES] = {purpose: {"challenge": challenge, "at": _now()}}


def take_challenge(request: HttpRequest, purpose: str) -> dict[str, Any] | None:
    """Gives it out once, also when the answer turns out to be wrong."""
    kept = request.session.pop(CHALLENGES, {}).get(purpose)
    if kept is None or not _is_fresh(kept["at"], CHALLENGE_TIME):
        return None
    challenge: dict[str, Any] = kept["challenge"]
    return challenge


def _now() -> str:
    return clock.now().isoformat()


def _is_fresh(moment: str | None, limit: timedelta) -> bool:
    return moment is not None and clock.now() - datetime.fromisoformat(moment) <= limit
