"""Have I Been Pwned: a public list of passwords from breaches.

The service receives five characters of a SHA-1 digest and returns every ending it knows, so it
learns neither the password nor its digest.
"""

import hashlib

import httpx

from core.auth.application.ports import BreachCheckUnavailableError

ADDRESS = "https://api.pwnedpasswords.com/range/"
PREFIX_LENGTH = 5
TIMEOUT_SECONDS = 3.0


class PwnedPasswords:
    def __init__(self, transport: httpx.BaseTransport | None = None) -> None:
        self._transport = transport

    def contains(self, password: str) -> bool:
        digest = hashlib.sha1(password.encode(), usedforsecurity=False).hexdigest().upper()
        prefix, ending = digest[:PREFIX_LENGTH], digest[PREFIX_LENGTH:]
        for line in self._known_endings(prefix).splitlines():
            known, _, count = line.partition(":")
            if known == ending:
                # Lines with zero are padding that hides the size of the answer.
                return count.strip() != "0"
        return False

    def _known_endings(self, prefix: str) -> str:
        try:
            with httpx.Client(transport=self._transport, timeout=TIMEOUT_SECONDS) as client:
                response = client.get(f"{ADDRESS}{prefix}", headers={"Add-Padding": "true"})
        except httpx.HTTPError as error:
            raise BreachCheckUnavailableError from error
        if response.status_code != httpx.codes.OK:
            raise BreachCheckUnavailableError
        return response.text
