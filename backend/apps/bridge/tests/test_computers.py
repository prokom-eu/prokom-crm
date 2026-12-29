"""Computers in the company and their tokens (docs/08 §2, docs/21 §2 step 0.7)."""

from datetime import timedelta

import pytest

from apps.bridge.application.commands import (
    ClientExistsError,
    InvalidClientNameError,
    UnknownClientError,
    accept_batch,
    add_client,
    issue_token,
    withdraw_token,
)
from apps.bridge.application.queries import client_states
from apps.bridge.application.receiving import client_with, note_refusal
from apps.bridge.application.tokens import digest_of, new_token
from apps.bridge.models import BridgeClient
from apps.bridge.tests.builders import TOKEN, batch, computer, program
from core.actions.application.context import Context
from core.auth.tests.builders import CLOCK, NOW, staff
from core.calendar.clock import FixedClock
from core.domain.ids import new_id
from core.events.models import Event
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


def owner(key: str = "k1") -> Context:
    boss = staff(f"szef-{key}@example.test", role=Role.OWNER)
    return Context.for_person(boss, clock=CLOCK, idempotency_key=key)


def test_new_computer_gets_in_only_after_a_token_is_issued() -> None:
    ctx = owner()
    client_id = add_client(ctx, name="  Serwer w biurze ")
    assert client_states()[0].name == "Serwer w biurze"
    assert not client_states()[0].has_token
    token = new_token()

    issue_token(ctx, client_id=client_id, token_digest=digest_of(token))

    assert client_with(token) == (client_id, True)
    assert client_states()[0].has_token


def test_token_is_nowhere_in_the_database() -> None:
    ctx, token = owner(), new_token()
    client_id = add_client(ctx, name="Serwer w biurze")
    issue_token(ctx, client_id=client_id, token_digest=digest_of(token))

    saved = [*BridgeClient.objects.values(), *Event.objects.values()]

    assert token not in str(saved)
    assert digest_of(token) not in str([*Event.objects.values()])


def test_every_token_is_different_and_long() -> None:
    assert new_token() != new_token()
    assert len(new_token()) >= 43


def test_new_token_ends_the_old_one() -> None:
    client = computer()
    token = new_token()

    issue_token(owner(), client_id=client.pk, token_digest=digest_of(token))

    assert client_with(TOKEN) == (None, False)
    assert client_with(token) == (client.pk, True)


def test_withdrawn_token_is_known_but_lets_nobody_in() -> None:
    client = computer()
    other = computer("Laptop serwisu", token="another-example-token")

    withdraw_token(owner(), client_id=client.pk)

    assert client_with(TOKEN) == (client.pk, False)
    assert client_with("another-example-token") == (other.pk, True)
    with pytest.raises(UnknownClientError):
        accept_batch(program(), client_id=client.pk, batch=batch(), program_version="0.1.0")


@pytest.mark.parametrize("name", ["", "   ", "a" * 101, "Serwer\nw biurze"])
def test_computer_needs_a_name(name: str) -> None:
    with pytest.raises(InvalidClientNameError):
        add_client(owner(), name=name)


def test_two_computers_cannot_share_a_name() -> None:
    computer("Serwer w biurze")

    with pytest.raises(ClientExistsError):
        add_client(owner(), name="Serwer w biurze")


def test_unknown_computer_is_refused() -> None:
    with pytest.raises(UnknownClientError):
        withdraw_token(owner(), client_id=new_id())


def test_flood_of_wrong_tokens_does_not_flood_the_log() -> None:
    """The log cannot be cleaned; each computer still has its own note."""
    client = computer()
    refusals = Event.objects.filter(type="bridge.token_refused")
    for _attempt in range(3):
        note_refusal(program(), client_id=None)
        note_refusal(program(), client_id=client.pk)
    assert [event.payload["data"]["client_id"] for event in refusals.order_by("id")] == [
        None,
        str(client.pk),
    ]

    later = FixedClock(NOW + timedelta(minutes=11))
    note_refusal(program(clock=later), client_id=None)

    assert refusals.count() == 3
