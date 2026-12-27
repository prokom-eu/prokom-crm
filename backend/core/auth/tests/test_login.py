import contextlib
from datetime import timedelta

import pytest
from django.db import transaction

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
from core.auth.models import LoginAddress, StaffUser, Throttle
from core.auth.tests.builders import CLOCK, NOW, PASSWORD, staff
from core.calendar.clock import FixedClock
from core.events.models import Event

pytestmark = pytest.mark.django_db
OFFICE = "192.0.2.10"


def log_in(
    password: str = PASSWORD,
    *,
    email: str = "anna@example.test",
    address: str = OFFICE,
    clock: FixedClock = CLOCK,
) -> StaffUser:
    return check_password(email, password, address=address, session_of=None, clock=clock)


def fail(times: int, *, email: str = "anna@example.test") -> None:
    for _ in range(times):
        with pytest.raises(InvalidCredentialsError):
            log_in("wrong password", email=email)


def event_types() -> list[str]:
    return list(Event.objects.order_by("id").values_list("type", flat=True))


def address_of(event: Event) -> str:
    return LoginAddress.objects.get(event_id=event.pk).address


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
    event = Event.objects.get(type="login.blocked")
    assert (event.actor_kind, event.subject_id, event.occurred_at) == ("anonymous", user.pk, NOW)


def test_place_is_taken_before_the_password_is_checked() -> None:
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


def test_block_of_an_address_is_recorded_with_the_address() -> None:
    for _ in range(ADDRESS_LIMIT.count - 1):
        reserve_attempt(Scope.ADDRESS, OFFICE, ADDRESS_LIMIT, clock=CLOCK)
    with pytest.raises(InvalidCredentialsError):
        log_in("wrong password")

    event = Event.objects.get(type="address.blocked")
    assert address_of(event) == OFFICE
    # One request, so one number.
    assert Event.objects.values("type").distinct().count() == 2
    assert Event.objects.values("correlation_id").distinct().count() == 1


def test_failed_login_records_where_it_came_from() -> None:
    fail(1)

    assert address_of(Event.objects.get()) == OFFICE


def test_log_that_cannot_be_cleaned_holds_no_address() -> None:
    fail(6)

    contents = list(Event.objects.values_list("payload", flat=True))
    assert contents
    assert OFFICE not in str(contents)


def test_address_can_be_removed_and_the_trace_stays() -> None:
    fail(1)

    LoginAddress.objects.all().delete()

    assert Event.objects.get().type == "login.failed"


def test_changing_the_address_inside_one_network_does_not_give_more_attempts() -> None:
    """One subscriber of IPv6 gets a whole /64 network."""
    for number in range(ADDRESS_LIMIT.count):
        with contextlib.suppress(InvalidCredentialsError):
            log_in("x", email=f"p{number}@example.test", address=f"2001:db8:0:1::{number:x}")

    with pytest.raises(TooManyAttemptsError):
        log_in("x", email="next@example.test", address="2001:db8:0:1:ffff::1")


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
            check_second_factor(user, SecondFactor.TOTP, "000000", session_of=None, clock=CLOCK)

    with pytest.raises(TooManyAttemptsError):
        check_second_factor(user, SecondFactor.RECOVERY_CODE, code, session_of=None, clock=CLOCK)

    assert event_types()[-1] == "second_factor.blocked"


def test_knowing_the_password_does_not_give_more_guesses_of_the_second_factor() -> None:
    user = staff()
    for _ in range(6):
        log_in()
        with pytest.raises(InvalidSecondFactorError):
            check_second_factor(user, SecondFactor.TOTP, "000000", session_of=None, clock=CLOCK)
    log_in()

    with pytest.raises(TooManyAttemptsError):
        check_second_factor(user, SecondFactor.TOTP, "000000", session_of=None, clock=CLOCK)


def test_second_factor_does_not_open_an_account_disabled_in_the_meantime() -> None:
    user = staff()
    code = replace_recovery_codes(user, clock=CLOCK)[0]
    user.is_active = False

    with pytest.raises(InvalidSecondFactorError):
        check_second_factor(user, SecondFactor.RECOVERY_CODE, code, session_of=None, clock=CLOCK)


def test_correct_code_clears_earlier_mistakes() -> None:
    user = staff()
    codes = replace_recovery_codes(user, clock=CLOCK)

    for code in codes[:2]:
        for _ in range(5):
            with pytest.raises(InvalidSecondFactorError):
                check_second_factor(user, SecondFactor.TOTP, "000000", session_of=None, clock=CLOCK)
        check_second_factor(user, SecondFactor.RECOVERY_CODE, code, session_of=None, clock=CLOCK)


def test_refusal_cannot_be_rolled_back_together_with_its_counter() -> None:
    with pytest.raises(RuntimeError, match="durable"), transaction.atomic():
        Throttle.objects.exists()
        reserve_attempt(Scope.ACCOUNT, "anna@example.test", ACCOUNT_LIMIT, clock=CLOCK)


def test_use_of_a_recovery_code_is_recorded() -> None:
    user = staff()
    code = replace_recovery_codes(user, clock=CLOCK)[0]

    check_second_factor(user, SecondFactor.RECOVERY_CODE, code, session_of=None, clock=CLOCK)

    event = Event.objects.get(type="second_factor.accepted")
    assert (event.actor_id, event.subject_id) == (user.pk, user.pk)
    assert event.payload == {"data": {"method": "recovery_code", "session_of": None}}
