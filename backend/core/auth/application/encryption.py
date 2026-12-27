"""Secrets of authenticators are unreadable for someone who has only a copy of the database."""

from base64 import urlsafe_b64encode

import structlog
from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from django.conf import settings
from django.utils.encoding import force_bytes

logger = structlog.get_logger(__name__)


def encrypt(text: str) -> str:
    return _cipher().encrypt(text.encode()).decode()


def decrypt(token: str) -> str | None:
    """None when the key was replaced and the old one is not in SECRET_KEY_FALLBACKS."""
    try:
        return _cipher().decrypt(token).decode()
    except InvalidToken:
        logger.exception("secret_unreadable")
        return None


def _cipher() -> MultiFernet:
    # The first key encrypts; the others still read secrets saved before SECRET_KEY was replaced.
    return MultiFernet(
        [_fernet(secret) for secret in (settings.SECRET_KEY, *settings.SECRET_KEY_FALLBACKS)]
    )


def _fernet(secret: str | bytes) -> Fernet:
    derivation = HKDF(algorithm=SHA256(), length=32, salt=None, info=b"core.auth.totp")
    return Fernet(urlsafe_b64encode(derivation.derive(force_bytes(secret))))
