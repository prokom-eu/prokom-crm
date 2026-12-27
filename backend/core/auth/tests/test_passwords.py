from typing import Any

import pytest
from django.contrib.auth import hashers

from core.auth.application.passwords import (
    WeakPasswordError,
    password_matches,
    set_password,
)
from core.auth.application.ports import BreachCheckUnavailableError
from core.auth.models import SecurityEvent
from core.auth.tests.builders import CLOCK, PASSWORD, staff
from tests.fakes import BREACHED_PASSWORD, UNCHECKABLE_PASSWORD

pytestmark = pytest.mark.django_db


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
    event = SecurityEvent.objects.get()
    assert (event.type, event.actor, event.subject) == ("password.changed", user, user)


def test_disabled_account_does_not_accept_its_password() -> None:
    assert not password_matches(staff(is_active=False), PASSWORD)


@pytest.mark.parametrize("exists", [True, False])
def test_unknown_account_costs_as_much_work_as_a_known_one(
    exists: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Otherwise the time of the answer would tell which addresses have an account."""
    user = staff() if exists else None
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
