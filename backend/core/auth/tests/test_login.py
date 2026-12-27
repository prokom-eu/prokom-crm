from datetime import timedelta

import pytest

from core.auth.application.login import (
    InvalidCredentialsError,
    InvalidSecondFactorError,
    SecondFactor,
    check_password,
    check_second_factor,
)
from core.auth.application.recovery_codes import replace_recovery_codes
from core.auth.application.throttling import (
    ACCOUNT_LIMIT,
    ADDRESS_LIMIT,
    Scope,
    TooManyAttemptsError,
    reserve_attempt,
)
from core.auth.models import SecurityEvent, StaffUser, Throttle
from core.auth.tests.builders import CLOCK, NOW, PASSWORD, staff
from core.calendar.clock import FixedClock

pytestmark = pytest.mark.django_db
OFFICE = "192.0.2.10"


def log_in(
    password: str = PASSWORD,
    *,
    email: str = "anna@example.test",
    address: str = OFFICE,
    clock: FixedClock = CLOCK,
) -> StaffUser:
    return check_password(email, password, address=address, clock=clock)


def fail(times: int, *, email: str = "anna@example.test") -> None:
    for _ in range(times):
        with pytest.raises(InvalidCredentialsError):
            log_in("wrong password", email=email)


def event_types() -> list[str]:
    return list(SecurityEvent.objects.order_by("id").values_list("type", flat=True))


def test_correct_password_finds_the_account() -> None:
    user = staff()

    assert log_in(email=" Anna@Example.test ") == user


@pytest.mark.parametrize("email", ["anna@example.test", "nobody@example.test"])
def test_six_mistakes_block_the_account_even_for_the_right_password(email: str) -> None:
    """The answer is the same for an address without an account."""
    staff()
    fail(6, email=email)

    with pytest.raises(TooManyAttemptsError) as caught:
        log_in(email=email)

    assert caught.value.details == {"retry_after": 900}


def test_block_ends_after_fifteen_minutes() -> None:
    user = staff()
    fail(6)

    assert log_in(clock=FixedClock(NOW + timedelta(minutes=15))) == user


def test_correct_password_clears_earlier_mistakes() -> None:
    staff()
    fail(5)
    log_in()

    fail(5)
    log_in()


def test_block_is_recorded_once_with_the_account() -> None:
    user = staff()
    fail(6)
    with pytest.raises(TooManyAttemptsError):
        log_in()

    assert event_types() == ["login.failed"] * 5 + ["login.blocked"]
    event = SecurityEvent.objects.get(type="login.blocked")
    assert (event.subject, event.occurred_at) == (user, NOW)


def test_parallel_guesses_do_not_exceed_the_limit() -> None:
    """Each request takes its place before the password is checked, not after."""
    for _ in range(6):
        reserve_attempt(Scope.ACCOUNT, "anna@example.test", ACCOUNT_LIMIT, clock=CLOCK)

    with pytest.raises(TooManyAttemptsError):
        reserve_attempt(Scope.ACCOUNT, "anna@example.test", ACCOUNT_LIMIT, clock=CLOCK)


def test_one_address_cannot_try_many_accounts() -> None:
    for _ in range(ADDRESS_LIMIT.count - 1):
        reserve_attempt(Scope.ADDRESS, OFFICE, ADDRESS_LIMIT, clock=CLOCK)
    with pytest.raises(InvalidCredentialsError):
        log_in("wrong password", email="last@example.test")

    with pytest.raises(TooManyAttemptsError):
        log_in("wrong password", email="next@example.test")


def test_mistakes_of_one_person_do_not_block_the_rest_of_the_office() -> None:
    piotr = staff("piotr@example.test")
    fail(6)

    assert log_in(email="piotr@example.test") == piotr


def test_counters_do_not_store_the_typed_address() -> None:
    fail(1, email="nobody@example.test")

    assert not any("nobody" in key for key in Throttle.objects.values_list("key", flat=True))


def test_guessing_the_second_factor_is_blocked() -> None:
    user = staff()
    code = replace_recovery_codes(user, clock=CLOCK)[0]
    for _ in range(6):
        with pytest.raises(InvalidSecondFactorError):
            check_second_factor(user, SecondFactor.TOTP, "000000", clock=CLOCK)

    with pytest.raises(TooManyAttemptsError):
        check_second_factor(user, SecondFactor.RECOVERY_CODE, code, clock=CLOCK)

    assert event_types()[-1] == "second_factor.blocked"


def test_knowing_the_password_does_not_give_more_guesses_of_the_second_factor() -> None:
    user = staff()
    for _ in range(6):
        log_in()
        with pytest.raises(InvalidSecondFactorError):
            check_second_factor(user, SecondFactor.TOTP, "000000", clock=CLOCK)
    log_in()

    with pytest.raises(TooManyAttemptsError):
        check_second_factor(user, SecondFactor.TOTP, "000000", clock=CLOCK)


def test_use_of_a_recovery_code_is_recorded() -> None:
    user = staff()
    code = replace_recovery_codes(user, clock=CLOCK)[0]

    check_second_factor(user, SecondFactor.RECOVERY_CODE, code, clock=CLOCK)

    event = SecurityEvent.objects.get(type="second_factor.accepted")
    assert (event.subject, event.details) == (user, {"method": "recovery_code"})
