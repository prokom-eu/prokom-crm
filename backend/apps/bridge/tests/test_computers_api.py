"""Computers and tokens as the owner sees them."""

from datetime import timedelta
from typing import Any

import pytest
import time_machine

from apps.bridge.models import BridgeClient
from apps.bridge.tests.api import letter, send
from apps.bridge.tests.builders import computer
from core.auth.tests.browser import Browser, logged_in
from core.auth.tests.builders import NOW, staff
from core.domain.ids import new_id
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db
CLIENTS = "/api/v1/bridge/clients"


def ask(browser: Browser, method: str, address: str, data: object = None, key: str = "k1") -> Any:
    headers = {
        "X-CSRFToken": browser.cookies["csrftoken"].value,
        "Origin": browser.origin,
        "Idempotency-Key": key,
    }
    return getattr(browser, method)(address, data or {}, format="json", headers=headers)


def test_from_a_new_computer_to_the_first_batch() -> None:
    with time_machine.travel(NOW, tick=False):
        owner, _ = logged_in(staff(role=Role.OWNER))
        added = ask(owner, "post", CLIENTS, {"name": "Serwer w biurze"})
        assert added.status_code == 201
        token = ask(owner, "post", f"{CLIENTS}/{added.json()['id']}/token").json()["token"]

        assert send(letter(), token=token).status_code == 201

        assert owner.get(CLIENTS).json() == {
            "clients": [
                {
                    "id": added.json()["id"],
                    "name": "Serwer w biurze",
                    "has_token": True,
                    "last_seen_at": "2027-01-14T10:00:00+01:00",
                    "program_version": "0.1.0",
                    "data_until": {"customers": "2027-01-14T10:00:00+01:00"},
                }
            ]
        }


def test_withdrawn_token_ends_at_once() -> None:
    client = computer()
    owner, _ = logged_in(staff(role=Role.OWNER))
    assert send(letter()).status_code == 201

    assert ask(owner, "delete", f"{CLIENTS}/{client.pk}/token").status_code == 204

    assert send(letter()).status_code == 401
    assert not owner.get(CLIENTS).json()["clients"][0]["has_token"]


def test_new_token_needs_a_fresh_second_factor() -> None:
    """A stolen session must not be enough to connect a foreign computer."""
    client = computer(token=None)
    with time_machine.travel(NOW, tick=False) as clock:
        owner, _ = logged_in(staff(role=Role.OWNER))
        clock.shift(timedelta(minutes=30))
        response = ask(owner, "post", f"{CLIENTS}/{client.pk}/token")

    assert (response.status_code, response.json()["code"]) == (403, "confirmation_required")
    assert BridgeClient.objects.get().token_digest is None


def test_refusals_have_their_codes() -> None:
    computer("Serwer w biurze")
    owner, _ = logged_in(staff(role=Role.OWNER))

    same = ask(owner, "post", CLIENTS, {"name": "Serwer w biurze"})
    unknown = ask(owner, "delete", f"{CLIENTS}/{new_id()}/token")

    assert (same.status_code, same.json()["code"]) == (409, "bridge_client_exists")
    assert (unknown.status_code, unknown.json()["code"]) == (404, "unknown_bridge_client")
