"""Contents in a folder of the server, outside the code and any public folder (docs/03 §9)."""

import os
import re
from collections.abc import Iterable
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import BinaryIO

from django.conf import settings

from core.files.application.ports import MissingContentError

_KEY = re.compile(r"[0-9a-f]{64}")


class InvalidStorageKeyError(ValueError):
    """Anything but a SHA-256, e.g. a path that leads out of the folder."""


class LocalStorage:
    def __init__(self, root: Path | None = None) -> None:
        self._root = root or Path(settings.FILES_ROOT)

    def save(self, key: str, chunks: Iterable[bytes]) -> None:
        place = self._place_of(key)
        if place.exists():
            return
        place.parent.mkdir(parents=True, exist_ok=True)
        # why: written next to its place and moved at the end, so nobody ever sees a half of it.
        with NamedTemporaryFile(dir=place.parent, delete=False) as written:
            draft = Path(written.name)
            try:
                written.writelines(chunks)
                written.flush()
                os.fsync(written.fileno())
            except BaseException:
                written.close()
                draft.unlink()
                raise
        draft.replace(place)

    def open(self, key: str) -> BinaryIO:
        try:
            return self._place_of(key).open("rb")
        except FileNotFoundError as error:
            raise MissingContentError(key) from error

    def _place_of(self, key: str) -> Path:
        if not _KEY.fullmatch(key):
            raise InvalidStorageKeyError
        # why: folders with thousands of files are slow to list and to copy.
        return self._root / key[:2] / key
