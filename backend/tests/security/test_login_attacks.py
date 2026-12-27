"""Attempts to get in without the password, the second factor or the session of the person."""

import json
from datetime import timedelta
from typing import Any

import pytest
import time_machine
from django.conf import settings
from django.contrib.sessions.models import Session
from django.test import override_settings
from fido2.utils import websafe_encode
from rest_framework.utils.encoders import JSONEncoder

from core.auth.application.accounts import disable_account, reset_second_factor
from core.auth.application.locking import AccountChangedError
from core.auth.application.passkeys import add_passkey, begin_adding
from core.auth.application.passwords import set_password
from core.auth.application.recovery_codes import replace_recovery_codes
from core.auth.application.totp import begin_enrollment
from core.auth.models import LoginAddress, Passkey, RecoveryCode, StaffUser, TotpDevice
from core.auth.tests.browser import AUTH, Browser, enrolled_phone, logged_in
from core.auth.tests.builders import CLOCK, NOW, PASSWORD, staff
from core.auth.tests.software_key import SoftwareKey
from core.events.models import Event
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db
NEW_PASSWORD = "Niebieski-Rower-23"  # pragma: allowlist secret


@pytest.fixture(autouse=True)
def time() -> Any:
    with time_machine.travel(NOW, tick=False) as coordinates:
        yield coordinates


def change_password(user: StaffUser) -> None:
    set_password(user, NEW_PASSWORD, actor=user, clock=CLOCK)


def switch_off(user: StaffUser) -> None:
    disable_account(user, actor=staff("szef@example.test", role=Role.OWNER), clock=CLOCK)


# --- the password alone ---


def test_password_alone_opens_nothing() -> None:
    user = staff()
    enrolled_phone(user)
    browser = Browser()
    browser.give_password(user)

    response = browser.get(f"{AUTH}/me")

    assert (response.status_code, response.json()["code"]) == (401, "not_authenticated")


def test_thief_of_the_password_cannot_enroll_their_own_phone() -> None:
    user = staff()
    enrolled_phone(user)
    browser = Browser()
    browser.give_password(user)

    response = browser.send("enrollment/totp")

    assert (response.status_code, response.json()["code"]) == (409, "second_factor_exists")


@pytest.mark.parametrize("change", [change_password, switch_off])
def test_login_begun_before_the_change_cannot_be_finished(change: Any) -> None:
    user = staff()
    phone, _ = enrolled_phone(user)
    browser = Browser()
    browser.give_password(user)

    change(StaffUser.objects.get(pk=user.pk))

    assert browser.send("second-factor/totp", {"code": phone.code()}).status_code == 401
    assert not browser.is_logged_in()


def test_unfinished_login_expires(time: time_machine.Traveller) -> None:
    user = staff()
    phone, _ = enrolled_phone(user)
    browser = Browser()
    browser.give_password(user)
    time.shift(10 * 60 + 1)

    assert browser.send("second-factor/totp", {"code": phone.code()}).status_code == 401


def test_code_without_the_password_is_refused() -> None:
    phone, _ = enrolled_phone(staff())

    assert Browser().send("second-factor/totp", {"code": phone.code()}).status_code == 401


# --- the answer tells nothing ---


def test_answer_is_the_same_for_every_kind_of_account() -> None:
    staff("anna@example.test")
    staff("dawny@example.test", is_active=False)
    answers = {
        Browser().send("login", {"email": email, "password": password}).content
        for email, password in (
            ("anna@example.test", "wrong password"),
            ("dawny@example.test", PASSWORD),
            ("nikt@example.test", PASSWORD),
        )
    }

    assert len(answers) == 1


# --- a request of the thief that is still running when the person saves the account ---


def reset(user: StaffUser) -> None:
    reset_second_factor(user, actor=user, clock=CLOCK)


def add_key(user: StaffUser) -> None:
    key = SoftwareKey()
    options, challenge = begin_adding(user)
    add_passkey(user, "Klucz", challenge, key.register(json_of(options)), clock=CLOCK)


def json_of(options: Any) -> Any:
    return json.loads(json.dumps(options, cls=JSONEncoder))


@pytest.mark.parametrize("rescue", [change_password, switch_off, reset])
@pytest.mark.parametrize(
    "theft",
    [
        lambda user: replace_recovery_codes(user, clock=CLOCK),
        add_key,
        lambda user: set_password(user, "Haslo-Zlodzieja-99", actor=user, clock=CLOCK),
        begin_enrollment,
        reset,
    ],
    ids=["recovery codes", "passkey", "password", "phone", "reset"],
)
def test_running_request_of_the_thief_changes_nothing_after_the_rescue(
    theft: Any, rescue: Any
) -> None:
    user = staff()
    in_the_request_of_the_thief = StaffUser.objects.get(pk=user.pk)
    rescue(user)
    before = StaffUser.objects.values().get(pk=user.pk)

    with pytest.raises(AccountChangedError):
        theft(in_the_request_of_the_thief)

    assert StaffUser.objects.values().get(pk=user.pk) == before
    assert not Passkey.objects.exists()
    assert not RecoveryCode.objects.exists()
    assert not TotpDevice.objects.exists()


# --- the session ---


def test_session_identifier_changes_after_the_password_and_after_the_code() -> None:
    """An identifier planted in the browser of the victim is worth nothing."""
    user = staff()
    phone, _ = enrolled_phone(user)
    browser = Browser()
    browser.cookies["sessionid"] = "plantedbytheattacker"

    browser.give_password(user)
    after_password = browser.session_id()
    browser.send("second-factor/totp", {"code": phone.code()})

    assert len({"plantedbytheattacker", after_password, browser.session_id()}) == 3
    assert not Session.objects.filter(session_key=after_password).exists()


@pytest.mark.parametrize("change", [change_password, switch_off])
def test_change_of_the_account_ends_every_session(change: Any) -> None:
    user = staff()
    first, phone = logged_in(user)
    second = Browser()
    with time_machine.travel(NOW + timedelta(seconds=30), tick=False):
        second.log_in(user, phone)

    change(StaffUser.objects.get(pk=user.pk))

    assert not first.is_logged_in()
    assert not second.is_logged_in()


def test_unused_session_expires(time: time_machine.Traveller) -> None:
    browser, _ = logged_in(staff())

    time.shift(timedelta(hours=1, minutes=54))
    assert browser.is_logged_in()
    time.shift(timedelta(hours=1, minutes=54))
    assert browser.is_logged_in()
    time.shift(timedelta(hours=2, minutes=1))
    assert not browser.is_logged_in()


def test_session_ends_after_twelve_hours_even_when_used(time: time_machine.Traveller) -> None:
    browser, _ = logged_in(staff())
    for _ in range(11):
        time.shift(timedelta(hours=1))
        assert browser.is_logged_in()

    time.shift(timedelta(hours=1, seconds=1))

    assert not browser.is_logged_in()


def test_logged_in_session_survives_a_replacement_of_the_secret_key() -> None:
    browser, _ = logged_in(staff())

    with override_settings(
        SECRET_KEY="new-key",  # pragma: allowlist secret
        SECRET_KEY_FALLBACKS=[settings.SECRET_KEY],
    ):
        assert browser.is_logged_in()


# --- requests sent by another page ---


@pytest.mark.parametrize("address", ["login", "logout", "password", "second-factor/totp"])
def test_request_sent_by_another_page_is_refused(address: str) -> None:
    browser, _ = logged_in(staff())

    response = browser.post(f"{AUTH}/{address}", {}, format="json")

    assert (response.status_code, response.json()["code"]) == (403, "csrf_failed")
    assert browser.is_logged_in()


def test_token_of_the_person_does_not_help_another_page() -> None:
    browser, _ = logged_in(staff())
    browser.origin = "https://prokom-login.example"

    assert browser.send("logout").status_code == 403
    assert browser.is_logged_in()


# --- an unlocked computer, a stolen cookie ---


@pytest.mark.parametrize(
    ("method", "address", "data"),
    [
        ("post", "password", {"current_password": PASSWORD, "new_password": NEW_PASSWORD}),
        ("post", "recovery-codes", {}),
        ("post", "second-factor/reset", {}),
        ("post", "passkeys/options", {}),
        ("post", "passkeys", {"name": "x", "credential": {}}),
        ("delete", "passkeys/00000000-0000-0000-0000-000000000000", {}),
    ],
)
def test_sensitive_action_needs_a_fresh_confirmation(
    method: str, address: str, data: dict[str, Any], time: time_machine.Traveller
) -> None:
    browser, _ = logged_in(staff())
    time.shift(10 * 60 + 1)

    response = browser.send(address, data, method=method)

    assert (response.status_code, response.json()["code"]) == (403, "confirmation_required")


def test_guessing_the_password_on_the_change_screen_is_limited_too() -> None:
    browser, _ = logged_in(staff())
    guess = dict.fromkeys(("current_password", "new_password"), NEW_PASSWORD)

    statuses = [browser.send("password", guess).status_code for _ in range(7)]

    assert statuses == [400] * 6 + [429]


# --- the trace of a refused attempt ---


@pytest.mark.django_db(transaction=True)
def test_refused_attempt_leaves_a_trace_that_is_really_saved() -> None:
    """Saves for real: the transaction of an ordinary test would hide a missing one."""
    user = staff()
    enrolled_phone(user)
    guesser, thief = Browser(), Browser()
    thief.give_password(user)

    statuses = [
        guesser.give_password(user, "wrong password").status_code,
        thief.send("second-factor/totp", {"code": "000000"}).status_code,
    ]

    assert statuses == [400, 400]
    login = Event.objects.get(type="login.failed")
    assert LoginAddress.objects.get().event_id == login.pk
    assert Event.objects.filter(type="second_factor.failed").count() == 1


def sessions_of_refused() -> list[tuple[str, object]]:
    refused = Event.objects.filter(type__endswith=".failed").order_by("id")
    assert {one.actor_kind for one in refused} <= {"anonymous"}
    return [(one.type, one.payload["data"]["session_of"]) for one in refused]


WRONG_FACTORS: list[tuple[str, dict[str, object]]] = [
    ("second-factor/totp", {"code": "000000"}),
    ("second-factor/recovery-code", {"code": "AAAA-AAAA-AAAA"}),
    ("second-factor/passkey", {"credential": {}}),
]


@pytest.mark.parametrize(("address", "guess"), WRONG_FACTORS)
def test_trace_tells_a_guess_in_an_open_session_from_one_outside(
    address: str, guess: dict[str, object]
) -> None:
    """A stolen session and an attack from outside need different answers."""
    user = staff()
    stolen, _ = logged_in(user)
    outside = Browser()
    outside.give_password(user)

    stolen.send(address, guess)
    outside.send(address, guess)

    assert sessions_of_refused() == [
        ("second_factor.failed", str(user.pk)),
        ("second_factor.failed", None),
    ]


def test_trace_of_a_wrong_password_names_the_session_it_came_from() -> None:
    """A guess made by a colleague must not look like a stolen session of the boss."""
    anna, boss = staff(), staff("szef@example.test")
    browser, _ = logged_in(anna)

    browser.send("password", dict.fromkeys(("current_password", "new_password"), NEW_PASSWORD))
    browser.give_password(boss, "wrong password")
    Browser().give_password(boss, "wrong password")

    assert sessions_of_refused() == [
        ("login.failed", str(anna.pk)),
        ("login.failed", str(anna.pk)),
        ("login.failed", None),
    ]


def test_code_given_in_an_open_session_is_not_a_new_login(time: Any) -> None:
    user = staff()
    browser, phone = logged_in(user)
    time.shift(timedelta(minutes=1))

    assert browser.send("second-factor/totp", {"code": phone.code()}).status_code == 200

    accepted = Event.objects.filter(type="second_factor.accepted").order_by("id")
    assert [one.payload["data"]["session_of"] for one in accepted] == [None, str(user.pk)]


# --- the shared address of the office ---


def test_address_of_the_client_comes_from_our_nginx_only() -> None:
    """Behind Nginx every request has the same REMOTE_ADDR, so one guesser would block everybody."""
    user = staff()
    with override_settings(CLIENT_ADDRESS_HEADER="HTTP_X_REAL_IP"):
        browser = Browser()
        browser.defaults["HTTP_X_REAL_IP"] = "192.0.2.77"
        browser.give_password(user, "wrong password")
        browser.defaults["HTTP_X_REAL_IP"] = "not an address"
        browser.give_password(user, "wrong password")
    forger = Browser()
    forger.defaults["HTTP_X_REAL_IP"] = "192.0.2.78"
    forger.give_password(user, "wrong password")

    addresses = list(LoginAddress.objects.order_by("event_id").values_list("address", flat=True))
    assert addresses == ["192.0.2.77", "127.0.0.1", "127.0.0.1"]


# --- requests made to break the server ---

DEEP_CBOR = websafe_encode(b"\x81" * 100_000)
DEEP_JSON = websafe_encode(b"[" * 200_000)


@pytest.mark.parametrize(
    "body",
    [
        r'{"\ud800": 1}',
        r'{"email": "anna@example.test", "password": "\ud800"}',
        "[" * 200_000,
        "[]",
        "7",
        '"text"',
        "{",
    ],
    ids=["key", "value", "deep", "list", "number", "text", "cut"],
)
def test_nonsense_sent_without_logging_in_is_an_ordinary_refusal(body: str) -> None:
    browser = Browser()
    headers = {"X-CSRFToken": browser.cookies["csrftoken"].value}

    response = browser.generic("POST", f"{AUTH}/login", body, "application/json", headers=headers)

    assert response.status_code == 400
    assert response.headers["Content-Type"] == "application/problem+json"


@pytest.mark.parametrize(
    "response",
    [
        {"attestationObject": DEEP_CBOR, "clientDataJSON": "e30"},
        {"authenticatorData": "AA", "clientDataJSON": DEEP_JSON, "signature": "AA"},
        {"authenticatorData": DEEP_CBOR, "clientDataJSON": "e30", "signature": "AA"},
    ],
)
def test_deeply_nested_answer_of_a_key_is_an_ordinary_refusal(response: dict[str, str]) -> None:
    browser, _ = logged_in(staff())
    credential = {"id": "AA", "rawId": "AA", "type": "public-key", "response": response}
    browser.send("passkeys/options")
    added = browser.send("passkeys", {"name": "x", "credential": credential})
    browser.send("second-factor/passkey/options")
    checked = browser.send("second-factor/passkey", {"credential": credential})

    assert (added.status_code, checked.status_code) == (400, 400)
    assert Event.objects.filter(type="second_factor.failed").count() == 1


def test_key_with_an_identifier_longer_than_the_standard_allows_is_refused() -> None:
    browser, _ = logged_in(staff())
    key = SoftwareKey()
    key.credential_id = b"x" * 6000
    options = browser.send("passkeys/options").json()

    response = browser.send("passkeys", {"name": "x", "credential": key.register(options)})

    assert (response.status_code, response.json()["code"]) == (400, "invalid_passkey")


# --- unknown fields ---


@pytest.mark.parametrize("address", ["login", "password", "second-factor/totp", "passkeys"])
def test_unknown_field_is_an_error(address: str) -> None:
    browser, _ = logged_in(staff())

    response = browser.send(address, {"is_admin": True})

    assert (response.status_code, response.json()["code"]) == (400, "invalid")
    assert response.json()["errors"]["is_admin"] == ["Nieznane pole."]
