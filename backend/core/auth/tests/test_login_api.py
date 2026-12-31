"""Logging in seen from the browser (docs/05 §1)."""

import pytest
import time_machine

from core.auth.application.totp import has_second_factor
from core.auth.tests.browser import AUTH, Browser, Phone, enrolled_phone, logged_in
from core.auth.tests.builders import PASSWORD, staff
from core.events.models import Event
from core.permissions.roles import Role

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("time")]
NEW_PASSWORD = "Niebieski-Rower-23"  # pragma: allowlist secret


def test_person_logs_in_with_password_and_code() -> None:
    user = staff()
    phone, _ = enrolled_phone(user)
    browser = Browser()

    first = browser.give_password(user)
    assert first.json() == {"state": "second_factor", "methods": ["totp", "recovery_code"]}
    assert not browser.is_logged_in()

    second = browser.send("second-factor/totp", {"code": phone.code()})
    assert second.json() == {"state": "logged_in", "methods": ["totp", "recovery_code"]}
    assert browser.is_logged_in()


def test_person_logs_in_with_a_recovery_code() -> None:
    user = staff()
    _, codes = enrolled_phone(user)
    browser = Browser()
    browser.give_password(user)

    assert browser.send("second-factor/recovery-code", {"code": codes[0]}).status_code == 200
    assert browser.is_logged_in()


def test_first_login_ends_with_enrolling_the_phone() -> None:
    user = staff()
    browser = Browser()
    assert browser.give_password(user).json() == {"state": "enrollment", "methods": []}

    enrollment = browser.send("enrollment/totp").json()
    assert enrollment["uri"].startswith("otpauth://totp/")
    assert not browser.is_logged_in()

    phone = Phone(enrollment["secret"])
    confirmed = browser.send("enrollment/totp/confirm", {"code": phone.code()})

    assert len(confirmed.json()["codes"]) == 10
    assert browser.is_logged_in()


def test_wrong_code_does_not_finish_enrolling() -> None:
    browser = Browser()
    browser.give_password(staff())
    browser.send("enrollment/totp")

    response = browser.send("enrollment/totp/confirm", {"code": "000000"})

    assert (response.status_code, response.json()["code"]) == (400, "invalid_code")
    assert not browser.is_logged_in()


def test_screen_knows_at_which_step_the_person_is() -> None:
    user = staff()
    phone, _ = enrolled_phone(user)
    browser = Browser()

    states = [browser.get(f"{AUTH}/session").json()["state"]]
    browser.give_password(user)
    states.append(browser.get(f"{AUTH}/session").json()["state"])
    browser.send("second-factor/totp", {"code": phone.code()})
    states.append(browser.get(f"{AUTH}/session").json()["state"])

    assert states == ["anonymous", "second_factor", "logged_in"]


def test_person_sees_who_they_are_and_what_they_may_do() -> None:
    user = staff("szef@example.test", role=Role.OWNER)
    browser, _ = logged_in(user)

    assert browser.get(f"{AUTH}/me").json() == {
        "id": str(user.pk),
        "email": "szef@example.test",
        "full_name": "Anna Testowa",
        "role": "OWNER",
        "permissions": [
            "access.manage",
            "ai_gateway.use",
            "bridge.deliver",
            "bridge.manage",
            "capture.oversee",
            "capture.use",
            "cases.assign",
            "cases.edit",
            "cases.view",
            "catalog.edit",
            "catalog.set_rates",
            "catalog.view",
            "catalog.view_cost",
            "customers.edit",
            "customers.view",
            "feedback.send",
            "files.use",
            "modules.manage",
            "offers.approve",
            "offers.edit",
            "offers.send",
            "offers.send_unapproved",
            "offers.view",
            "offers.view_cost",
            "proposals.use",
            "search.use",
            "settings.manage",
            "tasks.edit",
            "tasks.view",
            "today.oversee",
            "today.view",
        ],
        "lines": [],
    }


def test_logging_out_ends_the_session_also_for_a_copied_cookie() -> None:
    browser, _ = logged_in(staff())
    copied = browser.session_id()

    assert browser.send("logout").status_code == 204

    thief = Browser()
    thief.cookies["sessionid"] = copied
    assert not browser.is_logged_in()
    assert not thief.is_logged_in()


def test_wrong_password_answers_with_a_problem() -> None:
    response = Browser().give_password(staff(), "wrong password")

    assert response.headers["Content-Type"] == "application/problem+json"
    assert response.json() == {
        "type": "urn:prokom:problem:invalid_credentials",
        "title": "Nieprawidłowe dane logowania.",
        "status": 400,
        "code": "invalid_credentials",
    }


def test_too_many_mistakes_tell_when_to_come_back() -> None:
    user, browser = staff(), Browser()
    for _ in range(6):
        browser.give_password(user, "wrong password")

    response = browser.give_password(user)

    assert (response.status_code, response.json()["code"]) == (429, "too_many_attempts")
    assert response.headers["Retry-After"] == "900"


def test_changed_password_logs_out_everywhere_and_works_at_once() -> None:
    user = staff()
    browser, _ = logged_in(user)

    response = browser.send(
        "password", {"current_password": PASSWORD, "new_password": NEW_PASSWORD}
    )

    assert response.status_code == 204
    assert not browser.is_logged_in()
    again = Browser().give_password(user, NEW_PASSWORD)
    assert again.json()["state"] == "second_factor"


def test_weak_new_password_is_refused_with_reasons() -> None:
    browser, _ = logged_in(staff())

    response = browser.send("password", {"current_password": PASSWORD, "new_password": "krótkie"})

    assert (response.status_code, response.json()["code"]) == (400, "weak_password")
    assert response.json()["reasons"] == ["password_too_short"]
    assert browser.is_logged_in()


def test_new_recovery_codes_replace_the_old_ones() -> None:
    user = staff()
    phone, old = enrolled_phone(user)
    browser = Browser()
    browser.log_in(user, phone)

    new = browser.send("recovery-codes").json()["codes"]

    assert len(set(new)) == 10
    assert browser.send("second-factor/recovery-code", {"code": old[0]}).status_code == 400
    assert browser.send("second-factor/recovery-code", {"code": new[0]}).status_code == 200


def test_person_can_go_back_after_the_password() -> None:
    user = staff()
    enrolled_phone(user)
    browser = Browser()
    browser.give_password(user)

    assert browser.send("logout").status_code == 204

    assert browser.get(f"{AUTH}/session").json()["state"] == "anonymous"


def test_person_replaces_a_lost_phone_after_logging_in_with_a_recovery_code() -> None:
    user = staff()
    _, codes = enrolled_phone(user)
    browser = Browser()
    browser.give_password(user)
    browser.send("second-factor/recovery-code", {"code": codes[0]})

    assert browser.send("second-factor/reset").status_code == 204

    assert not has_second_factor(user)
    assert not browser.is_logged_in()
    assert Browser().give_password(user).json()["state"] == "enrollment"
    assert Event.objects.filter(type="second_factor.reset", actor_id=user.pk).exists()


def test_confirmation_opens_sensitive_actions_again(time: time_machine.Traveller) -> None:
    browser, phone = logged_in(staff())
    time.shift(11 * 60)

    refused = browser.send("recovery-codes")
    confirmed = browser.send("second-factor/totp", {"code": phone.code()})

    assert (refused.status_code, refused.json()["code"]) == (403, "confirmation_required")
    assert confirmed.json()["state"] == "logged_in"
    assert browser.send("recovery-codes").status_code == 200
