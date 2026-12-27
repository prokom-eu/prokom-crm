"""Requests sent at the same moment, each on its own database connection."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pyotp
import pytest
from django.contrib.auth import hashers
from django.db import connection

from core.auth.application import recovery_codes
from core.auth.application.recovery_codes import recovery_code_matches, replace_recovery_codes
from core.auth.application.throttling import (
    ACCOUNT_LIMIT,
    ADDRESS_LIMIT,
    Scope,
    TooManyAttemptsError,
    forget_attempts,
    reserve_attempt,
)
from core.auth.application.totp import begin_enrollment, confirm_enrollment, totp_matches
from core.auth.tests.builders import CLOCK, NOW, staff

pytestmark = pytest.mark.django_db(transaction=True)
REQUESTS = 12


def accepted(attempt: Callable[[], bool]) -> int:
    """How many of the parallel requests succeeded."""

    def request(_number: int) -> bool:
        try:
            return attempt()
        finally:
            connection.close()

    with ThreadPoolExecutor(REQUESTS) as pool:
        return sum(pool.map(request, range(REQUESTS)))


def test_recovery_code_is_accepted_once(monkeypatch: pytest.MonkeyPatch) -> None:
    """The worst case: every request has already found the code unused."""
    everyone_found_it = Barrier(REQUESTS, timeout=3)

    def check_together(code: str, code_hash: str) -> bool:
        matches = hashers.check_password(code, code_hash)
        if matches:
            everyone_found_it.wait()
        return matches

    monkeypatch.setattr(recovery_codes, "check_password", check_together)
    user = staff()
    code = replace_recovery_codes(user, clock=CLOCK)[0]

    assert accepted(lambda: recovery_code_matches(user, code, clock=CLOCK)) == 1


def test_totp_code_is_accepted_once() -> None:
    user = staff()
    codes = pyotp.TOTP(begin_enrollment(user).secret)
    confirm_enrollment(user, codes.at(NOW - timedelta(seconds=30)), clock=CLOCK)

    assert accepted(lambda: totp_matches(user, codes.at(NOW), clock=CLOCK)) == 1


def test_guess_and_successful_login_at_the_same_moment_do_not_crash() -> None:
    def guess_or_log_in() -> bool:
        reserve_attempt(Scope.ACCOUNT, "anna@example.test", ADDRESS_LIMIT, clock=CLOCK)
        forget_attempts(Scope.ACCOUNT, "anna@example.test")
        return True

    for _ in range(5):
        assert accepted(guess_or_log_in) == REQUESTS


def test_number_of_guesses_does_not_exceed_the_limit() -> None:
    def guess() -> bool:
        try:
            reserve_attempt(Scope.ACCOUNT, "anna@example.test", ACCOUNT_LIMIT, clock=CLOCK)
        except TooManyAttemptsError:
            return False
        return True

    assert accepted(guess) == ACCOUNT_LIMIT.count
