"""Secrets are unreadable for someone who has only a copy of the database."""

from base64 import urlsafe_b64encode

import structlog
from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from django.conf import settings
from django.utils.encoding import force_bytes

logger = structlog.get_logger(__name__)


_AUTHENTICATORS = "core.auth.totp"


def encrypt(text: str, *, purpose: str = _AUTHENTICATORS) -> str:
    """Each purpose has a key of its own, so a secret moved to another table opens nothing."""
    return _cipher(purpose).encrypt(text.encode()).decode()


def decrypt(token: str, *, purpose: str = _AUTHENTICATORS) -> str | None:
    """None when the key was replaced and the old one is not in SECRET_KEY_FALLBACKS."""
    try:
        return _cipher(purpose).decrypt(token).decode()
    except InvalidToken:
        logger.exception("secret_unreadable")
        return None


def _cipher(purpose: str) -> MultiFernet:
    # The first key encrypts; the others still read secrets saved before SECRET_KEY was replaced.
    return MultiFernet(
        [
            _fernet(secret, purpose)
            for secret in (settings.SECRET_KEY, *settings.SECRET_KEY_FALLBACKS)
        ]
    )


def _fernet(secret: str | bytes, purpose: str) -> Fernet:
    derivation = HKDF(algorithm=SHA256(), length=32, salt=None, info=purpose.encode())
    return Fernet(urlsafe_b64encode(derivation.derive(force_bytes(secret))))
