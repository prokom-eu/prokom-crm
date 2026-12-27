import pytest

from core.auth.application.accounts import LastOwnerError, disable_account
from core.auth.models import SecurityEvent
from core.auth.tests.builders import CLOCK, staff
from core.permissions.application.access import AccessDeniedError
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


def test_disabled_account_loses_its_sessions_for_good() -> None:
    """Turning the account on again must not bring a stolen session back."""
    owner = staff("szef@example.test", role=Role.OWNER)
    user = staff()
    session = user.get_session_auth_hash()

    disable_account(user, actor=owner, clock=CLOCK)

    user.refresh_from_db()
    assert not user.is_active
    assert user.get_session_auth_hash() != session
    event = SecurityEvent.objects.get()
    assert (event.type, event.actor, event.subject) == ("account.disabled", owner, user)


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
