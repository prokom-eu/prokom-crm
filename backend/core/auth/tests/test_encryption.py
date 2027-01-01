from collections.abc import Iterator

import pytest
from django.test import override_settings

from core.auth.application.encryption import decrypt, encrypt

# Saved by the code from before purposes, under the key below.
SAVED_BEFORE = (
    "gAAAAABrOBh9jBX-_CiPQv95AyHmI60GYGOEGi9ynOCDiKFR2IVSyv71ECan"  # pragma: allowlist secret
    "_j06zyxj82L4VdNL-J4en8yHUm_gIxu0Oojc9Q=="  # pragma: allowlist secret
)


@pytest.fixture(autouse=True)
def key() -> Iterator[None]:
    with override_settings(SECRET_KEY="key-from-before"):  # pragma: allowlist secret
        yield


def test_secret_of_an_authenticator_saved_earlier_still_opens() -> None:
    """Otherwise nobody in the company could log in after the change."""
    assert decrypt(SAVED_BEFORE, purpose="core.auth.totp") == "made-up-secret"


def test_secret_moved_to_another_place_does_not_open() -> None:
    sealed = encrypt("made-up-secret", purpose="offers.link")

    assert decrypt(sealed, purpose="offers.link") == "made-up-secret"
    assert decrypt(sealed, purpose="core.auth.totp") is None
