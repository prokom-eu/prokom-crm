from collections.abc import Iterable
from typing import BinaryIO, Protocol


class MissingContentError(RuntimeError):
    """The database knows the file and the storage does not: a broken copy or a wrong folder."""


class FileStorage(Protocol):
    """Keeps contents under keys. It knows nothing about names, types and rights.

    The key is the SHA-256 of the content, so saving it again changes nothing.
    """

    def save(self, key: str, chunks: Iterable[bytes]) -> None:
        """All or nothing: an interrupted call leaves no half of a file."""

    def open(self, key: str) -> BinaryIO: ...
