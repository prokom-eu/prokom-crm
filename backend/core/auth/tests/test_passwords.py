from typing import Any

import pytest
from django.conf import settings
from django.contrib.auth import hashers
from django.db import IntegrityError
from django.test import override_settings

from core.auth.application.passwords import (
    WeakPasswordError,
    password_matches,
    set_password,
)
from core.auth.application.ports import BreachCheckUnavailableError
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK, PASSWORD, staff
from core.events.models import Event
from tests.fakes import BREACHED_PASSWORD, UNCHECKABLE_PASSWORD, QuickArgon2PasswordHasher

pytestmark = pytest.mark.django_db
NEW_KEY = {
    "SECRET_KEY": "new-key",  # pragma: allowlist secret
    "SECRET_KEY_FALLBACKS": [settings.SECRET_KEY],
}


def test_password_is_stored_as_argon2id() -> None:
    user = staff()

    set_password(user, "Nowe-haslo-na-rok", actor=user, clock=CLOCK)

    user.refresh_from_db()
    assert user.password.startswith("argon2$argon2id$")
    assert password_matches(user, "Nowe-haslo-na-rok")


@pytest.mark.parametrize(
    ("password", "reason"),
    [
        ("elevenchars", "password_too_short"),
        (BREACHED_PASSWORD, "password_breached"),
        ("anna@example.test", "password_too_similar"),
        ("anna-testowa", "password_too_similar"),
    ],
)
def test_weak_password_is_refused_and_the_old_one_stays(password: str, reason: str) -> None:
    user = staff()

    with pytest.raises(WeakPasswordError) as caught:
        set_password(user, password, actor=user, clock=CLOCK)

    assert caught.value.details == {"reasons": [reason]}
    user.refresh_from_db()
    assert password_matches(user, PASSWORD)


def test_twelve_characters_are_enough() -> None:
    user = staff()

    set_password(user, "twelve-chars", actor=user, clock=CLOCK)

    assert password_matches(user, "twelve-chars")


def test_password_that_cannot_be_checked_is_refused() -> None:
    user = staff()

    with pytest.raises(BreachCheckUnavailableError):
        set_password(user, UNCHECKABLE_PASSWORD, actor=user, clock=CLOCK)

    user.refresh_from_db()
    assert password_matches(user, PASSWORD)


def test_password_change_ends_every_session_and_leaves_a_trace() -> None:
    user = staff()
    session = user.get_session_auth_hash()

    set_password(user, "Nowe-haslo-na-rok", actor=user, clock=CLOCK)

    assert user.get_session_auth_hash() != session
    assert user.session_version == 1
    event = Event.objects.get()
    assert (event.type, event.actor_id) == ("password.changed", user.pk)
    assert event.subject_id == user.pk


def test_raising_the_session_version_is_enough_to_end_sessions() -> None:
    user = staff()
    session = user.get_session_auth_hash()

    user.session_version += 1

    assert user.get_session_auth_hash() != session


def test_sessions_survive_a_replacement_of_the_secret_key() -> None:
    user = staff()
    session = user.get_session_auth_hash()

    with override_settings(**NEW_KEY):
        assert user.get_session_auth_hash() != session
        assert session in user.get_session_auth_fallback_hash()


def test_address_with_capital_letters_cannot_be_stored() -> None:
    """Logging in would never find such an account."""
    with pytest.raises(IntegrityError):
        staff("Anna@example.test")


class EarlierHasher(QuickArgon2PasswordHasher):
    time_cost = QuickArgon2PasswordHasher.time_cost + 1


def staff_with_an_old_hash() -> StaffUser:
    hasher = EarlierHasher()
    user = staff()
    user.password = hasher.encode(PASSWORD, hasher.salt())
    user.save()
    assert hashers.get_hasher().must_update(user.password)
    return user


def test_stronger_hashing_does_not_bring_back_a_password_changed_meanwhile() -> None:
    """After a change of Argon2 settings logging in saves the hash again."""
    user = staff_with_an_old_hash()
    request_that_waits = StaffUser.objects.get(pk=user.pk)
    set_password(user, "Niebieski-Rower-23", actor=user, clock=CLOCK)
    changed = StaffUser.objects.get(pk=user.pk).password

    password_matches(request_that_waits, PASSWORD)

    assert StaffUser.objects.get(pk=user.pk).password == changed


def test_hash_with_old_settings_is_replaced_at_login() -> None:
    user = staff_with_an_old_hash()

    assert password_matches(user, PASSWORD)

    saved = StaffUser.objects.get(pk=user.pk)
    assert saved.password == user.password
    assert not hashers.get_hasher().must_update(saved.password)


def test_text_of_an_account_does_not_show_the_address() -> None:
    assert "@" not in str(staff())


def test_disabled_account_does_not_accept_its_password() -> None:
    assert not password_matches(staff(is_active=False), PASSWORD)


@pytest.mark.parametrize("account", ["active", "disabled", "unknown"])
def test_every_account_costs_the_same_work(account: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Otherwise the time of the answer would tell which addresses have an account."""
    user = None if account == "unknown" else staff(is_active=account == "active")
    hashed: list[str] = []
    for name in ("encode", "verify"):
        count_calls(name, hashed, monkeypatch)

    assert not password_matches(user, "wrong password")
    assert len(hashed) == 1


def count_calls(name: str, calls: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    hasher = type(hashers.get_hasher())
    original = getattr(hasher, name)

    def counted(*args: Any) -> Any:
        calls.append(name)
        return original(*args)

    monkeypatch.setattr(hasher, name, counted)
