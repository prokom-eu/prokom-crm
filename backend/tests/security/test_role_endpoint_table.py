"""Who may use which endpoint. A new endpoint without a row here stops CI (docs/21 §2, step 0.3)."""

from collections.abc import Iterator

import pytest
import time_machine
from django.urls import URLPattern, URLResolver, get_resolver

from core.auth.models import Passkey, StaffUser
from core.auth.tests.browser import Browser, enrolled_phone
from core.auth.tests.builders import NOW, staff
from core.auth.tests.software_key import SoftwareKey
from core.permissions.roles import Role

KEY = SoftwareKey()
ANONYMOUS = "anonymous"
HALF_WAY = "half way"
LOGGED_IN = {role.value for role in Role}
EVERYBODY = LOGGED_IN | {ANONYMOUS, HALF_WAY}
KNOWN_PERSON = LOGGED_IN | {HALF_WAY}

# Everybody outside the set gets 401 (nobody logged in) or 403 (no right).
TABLE: dict[tuple[str, str], set[str]] = {
    ("GET", "api/v1/health"): EVERYBODY,
    ("GET", "api/v1/auth/session"): EVERYBODY,
    ("POST", "api/v1/auth/login"): EVERYBODY,
    ("POST", "api/v1/auth/logout"): EVERYBODY,
    ("POST", "api/v1/auth/second-factor/totp"): KNOWN_PERSON,
    ("POST", "api/v1/auth/second-factor/recovery-code"): KNOWN_PERSON,
    ("POST", "api/v1/auth/second-factor/passkey/options"): KNOWN_PERSON,
    ("POST", "api/v1/auth/second-factor/passkey"): KNOWN_PERSON,
    ("POST", "api/v1/auth/enrollment/totp"): KNOWN_PERSON,
    ("POST", "api/v1/auth/enrollment/totp/confirm"): KNOWN_PERSON,
    ("GET", "api/v1/auth/me"): LOGGED_IN,
    ("POST", "api/v1/auth/password"): LOGGED_IN,
    ("POST", "api/v1/auth/recovery-codes"): LOGGED_IN,
    ("POST", "api/v1/auth/second-factor/reset"): LOGGED_IN,
    ("GET", "api/v1/auth/passkeys"): LOGGED_IN,
    ("POST", "api/v1/auth/passkeys"): LOGGED_IN,
    ("POST", "api/v1/auth/passkeys/options"): LOGGED_IN,
    ("DELETE", "api/v1/auth/passkeys/<uuid:pk>"): LOGGED_IN,
    ("GET", "api/v1/menu"): LOGGED_IN,
    ("GET", "api/v1/notifications"): LOGGED_IN,
    ("POST", "api/v1/notifications/read"): LOGGED_IN,
}


def endpoints(resolver: URLResolver, prefix: str = "") -> Iterator[tuple[str, str]]:
    for entry in resolver.url_patterns:
        route = f"{prefix}{entry.pattern}"
        if isinstance(entry, URLResolver):
            yield from endpoints(entry, route)
        else:
            yield from ((method, route) for method in methods(entry))


def methods(entry: URLPattern) -> list[str]:
    view = getattr(entry.callback, "cls", None)
    names = ("get", "post", "put", "patch", "delete", "head", "trace")
    return [name.upper() for name in names if hasattr(view, name)]


def test_every_endpoint_has_a_row_and_every_row_an_endpoint() -> None:
    assert set(endpoints(get_resolver())) == set(TABLE)


def browser_of(persona: str) -> tuple[Browser, StaffUser]:
    user = staff(role=Role.SALES if persona in {ANONYMOUS, HALF_WAY} else Role(persona))
    phone, _ = enrolled_phone(user)
    browser = Browser()
    if persona == HALF_WAY:
        browser.give_password(user)
    elif persona != ANONYMOUS:
        browser.log_in(user, phone)
    return browser, user


@pytest.mark.django_db
@pytest.mark.parametrize("persona", sorted(EVERYBODY))
@pytest.mark.parametrize(("method", "route"), TABLE)
def test_only_the_people_from_the_table_get_an_answer(
    method: str, route: str, persona: str
) -> None:
    with time_machine.travel(NOW, tick=False):
        browser, user = browser_of(persona)
        passkey = Passkey.objects.create(
            user=user,
            name="x",
            credential_id=KEY.credential_id,
            credential_data=KEY.credential_data(),
            created_at=NOW,
        )
        address = "/" + route.replace("<uuid:pk>", str(passkey.pk))
        token = browser.cookies["csrftoken"].value
        response = browser.generic(
            method, address, "{}", "application/json", headers={"X-CSRFToken": token}
        )

    refusal = 401 if persona in {ANONYMOUS, HALF_WAY} else 403
    if persona in TABLE[method, route]:
        assert response.status_code not in {401, 403, 404, 405}
        assert response.status_code < 500
    else:
        assert response.status_code == refusal
