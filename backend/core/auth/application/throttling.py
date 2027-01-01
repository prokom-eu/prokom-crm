"""Counting attempts to log in, by account and by address."""

from datetime import timedelta
from enum import StrEnum
from math import ceil

from django.db import transaction
from django.utils.crypto import salted_hmac

from core.auth.domain.attempts import AttemptLimit, Attempts
from core.auth.models import Throttle
from core.domain.clock import Clock
from core.domain.errors import DomainError

ACCOUNT_LIMIT = AttemptLimit(count=6, period=timedelta(minutes=15))
# why: the whole office shares one address, so it gets more attempts than one person.
ADDRESS_LIMIT = AttemptLimit(count=60, period=timedelta(minutes=15))


class Scope(StrEnum):
    ACCOUNT = "account"
    ADDRESS = "address"
    SECOND_FACTOR = "second_factor"
    # Guessing a link that opens something without an account.
    PUBLIC_LINK = "public_link"


class TooManyAttemptsError(DomainError, code="too_many_attempts"):
    """Carries `retry_after` in seconds."""


def reserve_attempt(scope: Scope, value: str, limit: AttemptLimit, *, clock: Clock) -> bool:
    """Counts the attempt before it is checked, so parallel guesses cannot exceed the limit.

    Returns whether this was the last allowed attempt.
    """
    now = clock.now()
    # why: durable, because a counter rolled back together with the refusal would count nothing.
    with transaction.atomic(durable=True):
        row, is_new = Throttle.objects.select_for_update().get_or_create(
            key=_key(scope, value), defaults={"count": 0, "window_started": now}
        )
        previous = None if is_new else Attempts(row.count, row.window_started, row.blocked_until)
        if previous and previous.blocked_until and limit.is_blocked(previous, now):
            retry_after = ceil((previous.blocked_until - now).total_seconds())
            raise TooManyAttemptsError(retry_after=retry_after)
        attempts = limit.next(previous, now)
        row.count = attempts.count
        row.window_started = attempts.window_started
        row.blocked_until = attempts.blocked_until
        row.save()
    return attempts.blocked_until is not None


def forget_attempts(scope: Scope, value: str) -> None:
    # why: not deleted, because a parallel attempt may be just about to lock this row.
    Throttle.objects.filter(key=_key(scope, value)).update(count=0, blocked_until=None)


def _key(scope: Scope, value: str) -> str:
    # why: people mistype and enter private addresses here; the table must not collect them.
    return salted_hmac("core.auth.throttle", f"{scope}:{value}", algorithm="sha256").hexdigest()
