"""Passkeys (WebAuthn): adding, logging in, removing, and attempts to cheat (docs/05 §1)."""

from typing import Any

import pytest

from core.auth.models import Passkey, StaffUser
from core.auth.tests.browser import AUTH, Browser, logged_in
from core.auth.tests.builders import staff
from core.auth.tests.software_key import SoftwareKey
from core.events.models import Event

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("time")]


def add(browser: Browser, key: SoftwareKey) -> Any:
    options = browser.send("passkeys/options").json()
    return browser.send("passkeys", {"name": "Klucz", "credential": key.register(options)})


def use(browser: Browser, key: SoftwareKey) -> Any:
    options = browser.send("second-factor/passkey/options").json()
    return browser.send("second-factor/passkey", {"credential": key.sign(options)})


def person_with_key(email: str = "anna@example.test") -> tuple[StaffUser, SoftwareKey]:
    user, key = staff(email), SoftwareKey()
    browser, _ = logged_in(user)
    assert add(browser, key).status_code == 201
    return user, key


def waiting_browser(user: StaffUser) -> Browser:
    browser = Browser()
    browser.give_password(user)
    return browser


def test_person_logs_in_with_a_passkey() -> None:
    user, key = person_with_key()
    browser = Browser()

    assert browser.give_password(user).json()["methods"] == ["totp", "recovery_code", "passkey"]
    assert use(browser, key).json()["state"] == "logged_in"

    assert browser.is_logged_in()
    accepted = Event.objects.filter(type="second_factor.accepted").order_by("id").last()
    assert accepted
    assert accepted.payload == {"data": {"method": "passkey", "session_of": None}}


def test_added_passkey_leaves_a_trace_and_is_listed() -> None:
    user = staff()
    browser, _ = logged_in(user)

    created = add(browser, SoftwareKey()).json()

    assert browser.get(f"{AUTH}/passkeys").json() == [created]
    assert created["name"] == "Klucz"
    event = Event.objects.get(type="passkey.added")
    assert (event.actor_id, event.subject_id) == (user.pk, user.pk)
    assert event.payload == {"data": {"passkey": created["id"]}}


def test_removed_passkey_no_longer_works_and_leaves_a_trace() -> None:
    user, key = staff(), SoftwareKey()
    browser, _ = logged_in(user)
    created = add(browser, key).json()

    assert browser.send(f"passkeys/{created['id']}", method="delete").status_code == 204

    assert use(waiting_browser(user), key).status_code == 400
    assert Event.objects.filter(type="passkey.removed", subject_id=user.pk).exists()


def test_key_of_another_person_is_refused() -> None:
    user, _ = person_with_key()
    _, foreign_key = person_with_key("piotr@example.test")
    browser = waiting_browser(user)

    response = use(browser, foreign_key)

    assert (response.status_code, response.json()["code"]) == (400, "invalid_second_factor")
    assert not browser.is_logged_in()


def test_answer_recorded_earlier_does_not_work_again() -> None:
    user, key = person_with_key()
    browser = waiting_browser(user)
    answer = key.sign(browser.send("second-factor/passkey/options").json())
    assert browser.send("second-factor/passkey", {"credential": answer}).status_code == 200

    other = waiting_browser(user)
    other.send("second-factor/passkey/options")
    assert other.send("second-factor/passkey", {"credential": answer}).status_code == 400
    assert browser.send("second-factor/passkey", {"credential": answer}).status_code == 400


def test_challenge_is_used_up_by_a_failed_answer() -> None:
    user, key = person_with_key()
    browser = waiting_browser(user)
    good = key.sign(browser.send("second-factor/passkey/options").json())
    browser.send("second-factor/passkey", {"credential": {"id": "nonsense"}})

    assert browser.send("second-factor/passkey", {"credential": good}).status_code == 400


def test_challenge_expires(time: Any) -> None:
    user, key = person_with_key()
    browser = waiting_browser(user)
    answer = key.sign(browser.send("second-factor/passkey/options").json())
    time.shift(5 * 60 + 1)

    assert browser.send("second-factor/passkey", {"credential": answer}).status_code == 400


def test_challenge_for_adding_a_key_does_not_confirm_the_person() -> None:
    user, key = staff(), SoftwareKey()
    browser, _ = logged_in(user)
    add(browser, key)
    adding = browser.send("passkeys/options").json()["publicKey"]
    answer = key.sign({"publicKey": {"rpId": adding["rp"]["id"], **adding}})

    assert browser.send("second-factor/passkey", {"credential": answer}).status_code == 400


@pytest.mark.parametrize("behind", [1, 2])
def test_copied_key_is_noticed_by_its_counter(behind: int) -> None:
    """The copy sends the value used last time, or zero."""
    user, key = person_with_key()
    use(waiting_browser(user), key)
    key.counter -= behind

    assert use(waiting_browser(user), key).status_code == 400


def test_key_without_a_counter_works_every_time() -> None:
    """Passkeys kept in a password manager always send zero."""
    user, key = person_with_key()
    for _ in range(2):
        key.counter = -1
        assert use(waiting_browser(user), key).status_code == 200


def test_answer_given_to_another_page_is_refused() -> None:
    """The main point of passkeys: a fake login page gets nothing."""
    user, key = person_with_key()
    key.origin = "https://prokom-login.example"

    assert use(waiting_browser(user), key).status_code == 400


def test_key_that_did_not_check_the_person_is_refused() -> None:
    user, key = person_with_key()
    key.verifies_person = False

    assert use(waiting_browser(user), key).status_code == 400


@pytest.mark.parametrize(
    "key",
    [SoftwareKey(origin="https://prokom-login.example"), SoftwareKey(verifies_person=False)],
    ids=["another page", "person not checked"],
)
def test_wrong_key_cannot_be_added(key: SoftwareKey) -> None:
    browser, _ = logged_in(staff())

    response = add(browser, key)

    assert (response.status_code, response.json()["code"]) == (400, "invalid_passkey")
    assert not Passkey.objects.exists()


def test_key_already_added_by_someone_cannot_be_added_again() -> None:
    _, key = person_with_key()
    browser, _ = logged_in(staff("piotr@example.test"))

    assert add(browser, key).status_code == 400
    assert Passkey.objects.count() == 1


@pytest.mark.parametrize(
    "credential",
    [
        {},
        {"id": "x"},
        {"id": "AA", "rawId": "AA", "type": "public-key", "response": {}},
        {"id": "AA", "rawId": "AA", "type": "public-key", "response": "AA"},
        {"id": 1, "rawId": 1, "type": 1, "response": 1},
        {
            "id": "AA",
            "rawId": "AA",
            "type": "public-key",
            "response": {"attestationObject": "AA", "clientDataJSON": "AA"},
        },
        {
            "id": "AA",
            "rawId": "AA",
            "type": "public-key",
            "response": {"authenticatorData": "AA", "clientDataJSON": "e30", "signature": "AA"},
        },
    ],
)
def test_nonsense_instead_of_a_key_is_an_ordinary_refusal(credential: dict[str, Any]) -> None:
    browser, _ = logged_in(staff())

    browser.send("passkeys/options")
    assert browser.send("passkeys", {"name": "x", "credential": credential}).status_code == 400
    browser.send("second-factor/passkey/options")
    assert browser.send("second-factor/passkey", {"credential": credential}).status_code == 400


def test_foreign_passkey_cannot_be_removed() -> None:
    person_with_key("piotr@example.test")
    browser, _ = logged_in(staff())

    response = browser.send(f"passkeys/{Passkey.objects.get().pk}", method="delete")

    assert (response.status_code, response.json()["code"]) == (403, "record_denied")
    assert Passkey.objects.count() == 1


def test_reset_of_the_second_factor_removes_passkeys_too() -> None:
    """The lost phone may be the passkey."""
    user = staff()
    browser, _ = logged_in(user)
    add(browser, SoftwareKey())

    browser.send("second-factor/reset")

    assert not Passkey.objects.exists()
