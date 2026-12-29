"""Tokens of the computers in the company. We keep only a digest (docs/21 §2)."""

import secrets
from hashlib import sha256

_BYTES = 32


def new_token() -> str:
    """Shown once, to the person who puts it in the settings of the program."""
    return secrets.token_urlsafe(_BYTES)


def digest_of(token: str) -> str:
    # why: a plain digest is enough here, unlike for a password: nobody guesses 256 random bits.
    return sha256(token.encode()).hexdigest()
