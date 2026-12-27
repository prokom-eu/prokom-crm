from datetime import timedelta

import pyotp
import pytest

from core.auth.application.totp import (
    InvalidCodeError,
    SecondFactorExistsError,
    begin_enrollment,
    confirm_enrollment,
    has_second_factor,
    totp_matches,
)
from core.auth.models import StaffUser, TotpDevice
from core.auth.tests.builders import CLOCK, NOW, staff
from core.calendar.clock import FixedClock

pytestmark = pytest.mark.django_db


def code_at(secret: str, seconds: int = 0) -> str:
    return pyotp.TOTP(secret).at(NOW + timedelta(seconds=seconds))


def enrolled(user: StaffUser) -> str:
    """The code of the previous period confirms the device, so the current one stays unused."""
    secret = begin_enrollment(user).secret
    confirm_enrollment(user, code_at(secret, -30), clock=CLOCK)
    return secret


def test_device_works_only_after_it_is_confirmed() -> None:
    user = staff()

    secret = begin_enrollment(user).secret

    assert not has_second_factor(user)
    assert not totp_matches(user, code_at(secret), clock=CLOCK)


def test_wrong_code_does_not_confirm_the_device() -> None:
    user = staff()
    secret = begin_enrollment(user).secret

    with pytest.raises(InvalidCodeError):
        confirm_enrollment(user, code_at(secret, 3600), clock=CLOCK)

    assert not has_second_factor(user)


def test_thief_of_the_password_cannot_replace_a_confirmed_device() -> None:
    user = staff()
    secret = enrolled(user)

    with pytest.raises(SecondFactorExistsError):
        begin_enrollment(user)
    with pytest.raises(SecondFactorExistsError):
        confirm_enrollment(user, code_at(secret), clock=CLOCK)


def test_code_works_once() -> None:
    user = staff()
    secret = enrolled(user)

    assert totp_matches(user, code_at(secret), clock=CLOCK)
    assert not totp_matches(user, code_at(secret), clock=CLOCK)


def test_code_that_confirmed_the_device_does_not_log_in() -> None:
    user = staff()
    secret = enrolled(user)

    assert not totp_matches(user, code_at(secret, -30), clock=CLOCK)


def test_code_older_than_the_last_used_one_is_refused() -> None:
    user = staff()
    secret = enrolled(user)
    assert totp_matches(user, code_at(secret, 30), clock=CLOCK)

    assert not totp_matches(user, code_at(secret), clock=CLOCK)


@pytest.mark.parametrize(("seconds", "accepted"), [(30, True), (60, False), (-60, False)])
def test_clock_of_the_phone_may_differ_by_half_a_minute(seconds: int, accepted: bool) -> None:
    user = staff()
    secret = begin_enrollment(user).secret
    confirm_enrollment(user, code_at(secret, -3600), clock=FixedClock(NOW - timedelta(hours=1)))

    assert totp_matches(user, code_at(secret, seconds), clock=CLOCK) is accepted


@pytest.mark.parametrize("code", ["", "12345", "1234567", "abcdef", "١٢٣٤٥٦"])
def test_text_that_is_not_a_code_is_refused(code: str) -> None:
    user = staff()
    enrolled(user)

    assert not totp_matches(user, code, clock=CLOCK)


def test_database_does_not_reveal_the_secret() -> None:
    user = staff()
    secret = enrolled(user)

    assert secret not in TotpDevice.objects.get(user=user).encrypted_secret


def test_address_for_the_authenticator_names_the_company_and_the_account() -> None:
    enrollment = begin_enrollment(staff())

    assert enrollment.uri.startswith("otpauth://totp/PRO-KOM%20System:anna%40example.test?")
