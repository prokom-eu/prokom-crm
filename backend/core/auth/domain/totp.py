"""One-time codes of an authenticator application (RFC 6238)."""

import hmac
from datetime import datetime

import pyotp

STEP_SECONDS = 30
DIGITS = 6
# Codes of the neighbouring periods are accepted, because clocks of phones differ a little.
ALLOWED_DRIFT = (-1, 0, 1)


def matching_step(secret: str, code: str, now: datetime) -> int | None:
    """The 30-second period the code belongs to, or None when it is wrong."""
    if len(code) != DIGITS or not (code.isascii() and code.isdigit()):
        return None
    current = int(now.timestamp()) // STEP_SECONDS
    codes = pyotp.TOTP(secret, digits=DIGITS, interval=STEP_SECONDS)
    for step in (current + drift for drift in ALLOWED_DRIFT):
        if hmac.compare_digest(codes.at(step * STEP_SECONDS), code):
            return step
    return None
