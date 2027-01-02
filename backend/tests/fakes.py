"""Stand-ins for the outside world, chosen in config/settings/test.py."""

from collections.abc import Iterable
from io import BytesIO
from typing import BinaryIO, ClassVar

from django.contrib.auth.hashers import Argon2PasswordHasher

from apps.offers.application.ports import Letter
from core.auth.application.ports import BreachCheckUnavailableError
from core.files.application.ports import MissingContentError

BREACHED_PASSWORD = "correct horse battery staple"  # pragma: allowlist secret
UNCHECKABLE_PASSWORD = "the service is down for this one"  # pragma: allowlist secret


class QuickArgon2PasswordHasher(Argon2PasswordHasher):
    time_cost = 1
    memory_cost = 8
    parallelism = 1


class FakeBreachedPasswords:
    def contains(self, password: str) -> bool:
        if password == UNCHECKABLE_PASSWORD:
            raise BreachCheckUnavailableError
        return password == BREACHED_PASSWORD


class FakePdf:
    """Gives the page back as it came, so a test reads its words."""

    fails_with: ClassVar[Exception | None] = None

    def render(self, html: str) -> bytes:
        if self.fails_with:
            raise self.fails_with
        return html.encode()


class InMemoryMailer:
    sent: ClassVar[list[Letter]] = []
    fails_with: ClassVar[Exception | None] = None

    def send(self, letter: Letter) -> None:
        if self.fails_with:
            raise self.fails_with
        self.sent.append(letter)


class MemoryStorage:
    """Contents live in the process. Every request makes its own object, so they are shared."""

    shared: ClassVar[dict[str, bytes]] = {}

    def __init__(self, contents: dict[str, bytes] | None = None) -> None:
        self._contents = self.shared if contents is None else contents

    def save(self, key: str, chunks: Iterable[bytes]) -> None:
        self._contents[key] = b"".join(chunks)

    def open(self, key: str) -> BinaryIO:
        try:
            return BytesIO(self._contents[key])
        except KeyError as error:
            raise MissingContentError(key) from error
