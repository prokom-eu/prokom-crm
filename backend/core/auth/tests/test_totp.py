from datetime import timedelta

import pyotp
import pytest
from django.conf import settings
from django.test import override_settings

from core.auth.application.recovery_codes import recovery_code_matches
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
from core.events.models import Event

pytestmark = pytest.mark.django_db
NEW_KEY = {
    "SECRET_KEY": "new-key",  # pragma: allowlist secret
    "SECRET_KEY_FALLBACKS": [settings.SECRET_KEY],
}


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


def test_secret_saved_before_the_key_was_replaced_still_works() -> None:
    user = staff()
    secret = enrolled(user)

    with override_settings(**NEW_KEY):
        assert totp_matches(user, code_at(secret), clock=CLOCK)


def test_secret_that_cannot_be_read_refuses_instead_of_crashing() -> None:
    user = staff()
    secret = enrolled(user)

    with override_settings(**{**NEW_KEY, "SECRET_KEY_FALLBACKS": []}):
        assert not totp_matches(user, code_at(secret), clock=CLOCK)


def test_enrolled_person_gets_working_recovery_codes_and_a_trace() -> None:
    user = staff()
    secret = begin_enrollment(user).secret

    codes = confirm_enrollment(user, code_at(secret), clock=CLOCK)

    assert recovery_code_matches(user, codes[9], clock=CLOCK)
    types = Event.objects.values_list("type", "actor_id", "subject_id")
    assert set(types) == {
        ("second_factor.enrolled", user.pk, user.pk),
        ("recovery_codes.replaced", user.pk, user.pk),
    }
    assert Event.objects.values("correlation_id").distinct().count() == 1


def test_database_does_not_reveal_the_secret() -> None:
    user = staff()
    secret = enrolled(user)

    assert secret not in TotpDevice.objects.get(user=user).encrypted_secret


def test_address_for_the_authenticator_names_the_company_and_the_account() -> None:
    enrollment = begin_enrollment(staff())

    assert enrollment.uri.startswith("otpauth://totp/PRO-KOM%20System:anna%40example.test?")
