import pyotp
import pytest

from core.auth.application.accounts import LastOwnerError, disable_account, reset_second_factor
from core.auth.application.recovery_codes import recovery_code_matches
from core.auth.application.totp import begin_enrollment, confirm_enrollment, has_second_factor
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK, NOW, staff
from core.events.models import Event
from core.permissions.application.access import AccessDeniedError
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


def enroll(user: StaffUser) -> list[str]:
    code = pyotp.TOTP(begin_enrollment(user).secret).at(NOW)
    return confirm_enrollment(user, code, clock=CLOCK)


def test_disabled_account_loses_its_sessions_for_good() -> None:
    """Turning the account on again must not bring a stolen session back."""
    owner = staff("szef@example.test", role=Role.OWNER)
    user = staff()
    session = user.get_session_auth_hash()

    disable_account(user, actor=owner, clock=CLOCK)

    user.refresh_from_db()
    assert not user.is_active
    assert user.get_session_auth_hash() != session
    event = Event.objects.get()
    assert (event.type, event.subject_id) == ("account.disabled", user.pk)
    assert (event.actor_kind, event.actor_id) == ("human", owner.pk)


def test_disabling_twice_leaves_one_trace() -> None:
    owner = staff("szef@example.test", role=Role.OWNER)
    user = staff()

    for _ in range(2):
        disable_account(user, actor=owner, clock=CLOCK)

    assert Event.objects.count() == 1


def test_reset_touches_only_this_person() -> None:
    owner = staff("szef@example.test", role=Role.OWNER)
    other = staff("piotr@example.test")
    codes = enroll(other)

    reset_second_factor(staff(), actor=owner, clock=CLOCK)

    assert has_second_factor(other)
    assert recovery_code_matches(other, codes[0], clock=CLOCK)


def test_lost_phone_is_replaced_by_enrolling_again() -> None:
    owner = staff("szef@example.test", role=Role.OWNER)
    user = staff()
    codes = enroll(user)
    session = user.get_session_auth_hash()

    reset_second_factor(user, actor=owner, clock=CLOCK)

    user.refresh_from_db()
    assert not has_second_factor(user)
    assert not recovery_code_matches(user, codes[0], clock=CLOCK)
    assert user.get_session_auth_hash() != session
    event = Event.objects.get(type="second_factor.reset")
    assert (event.actor_id, event.subject_id) == (owner.pk, user.pk)
    begin_enrollment(user)


def test_person_may_reset_their_own_second_factor() -> None:
    user = staff()
    enroll(user)

    reset_second_factor(user, actor=user, clock=CLOCK)

    assert not has_second_factor(user)


def test_person_without_the_right_cannot_reset_the_second_factor_of_another() -> None:
    owner = staff("szef@example.test", role=Role.OWNER)
    enroll(owner)

    with pytest.raises(AccessDeniedError):
        reset_second_factor(owner, actor=staff(), clock=CLOCK)

    assert has_second_factor(owner)


def test_person_without_the_right_cannot_disable_an_account() -> None:
    owner = staff("szef@example.test", role=Role.OWNER)

    with pytest.raises(AccessDeniedError):
        disable_account(owner, actor=staff(), clock=CLOCK)

    owner.refresh_from_db()
    assert owner.is_active


def test_last_owner_cannot_be_disabled() -> None:
    """Nobody could manage accounts any more."""
    owner = staff("szef@example.test", role=Role.OWNER)
    staff("dawny@example.test", role=Role.OWNER, is_active=False)

    with pytest.raises(LastOwnerError):
        disable_account(owner, actor=owner, clock=CLOCK)


def test_one_of_two_owners_can_be_disabled() -> None:
    owner = staff("szef@example.test", role=Role.OWNER)
    second = staff("drugi@example.test", role=Role.OWNER)

    disable_account(second, actor=owner, clock=CLOCK)

    second.refresh_from_db()
    assert not second.is_active
