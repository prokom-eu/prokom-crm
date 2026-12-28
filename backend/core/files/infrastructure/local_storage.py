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
        # why: other programs of the server have no business here, not even with the names.
        self._root.mkdir(mode=0o700, parents=True, exist_ok=True)
        place.parent.mkdir(mode=0o700, exist_ok=True)
        # why: written next to its place and moved at the end, so nobody ever sees a half of it.
        written = NamedTemporaryFile(dir=place.parent, delete=False)  # noqa: SIM115 why: see below
        draft = Path(written.name)
        # why: on a full disk closing fails as well, and the draft has to go away also then.
        try:
            with written:
                written.writelines(chunks)
                written.flush()
                os.fsync(written.fileno())
            _put(draft, place)
        finally:
            draft.unlink(missing_ok=True)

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


def _put(draft: Path, place: Path) -> None:
    try:
        draft.replace(place)
    except OSError:
        # why: Windows does not replace a file that somebody reads. The key is the content, so the
        # one that is already there is just as good.
        if not place.exists():
            raise
