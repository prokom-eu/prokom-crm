"""From a stream of bytes to a file of a record (docs/05 §9)."""

from collections.abc import Iterator
from datetime import timedelta
from hashlib import sha256
from typing import BinaryIO
from uuid import UUID

from config.container import file_storage
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.domain.clock import Clock
from core.domain.errors import DomainError
from core.domain.ids import ObjectRef
from core.files.application.commands import Content, save_file
from core.files.application.owners import owner_changed_by
from core.files.domain.media import HEAD, media_type_of
from core.files.models import StoredFile

LARGEST_FILE = 20 * 1024 * 1024
# why: a whole installation is well over a hundred photos; a stolen session wants thousands.
MOST_IN_AN_HOUR = 300
LONGEST_NAME = 200
_HOUR = timedelta(hours=1)
_CHUNK = 64 * 1024


class FileTooLargeError(DomainError, code="file_too_large"):
    pass


class InvalidFileNameError(DomainError, code="invalid_file_name"):
    """Too long, or with characters that could cheat a person or a program."""


class TooManyFilesError(DomainError, code="too_many_files"):
    pass


def add_file(ctx: Context, *, owner: ObjectRef, name: str, content: BinaryIO) -> UUID:
    """The rights come first, so nothing of a refused file reaches the storage.

    The action checks them again in its transaction. When it still fails, the content stays in
    the storage without a record, and nobody can reach it.
    """
    person = ctx.require_person()
    owner_changed_by(person, owner)
    _require_plain(name)
    _require_allowance(person, ctx.clock)
    media_type = media_type_of(name, content.read(HEAD))
    described = _describe(content, media_type)
    content.seek(0)
    file_storage().save(described.sha256, _chunks(content))
    return save_file(ctx, owner=owner, name=name, content=described)


def _require_plain(name: str) -> None:
    # why: `isprintable` also refuses characters that turn the direction of the text.
    if not 0 < len(name) <= LONGEST_NAME or not name.isprintable() or set(name) & {"/", "\\"}:
        raise InvalidFileNameError


def _require_allowance(person: StaffUser, clock: Clock) -> None:
    lately = StoredFile.objects.filter(added_by=person, added_at__gt=clock.now() - _HOUR)
    if lately.count() >= MOST_IN_AN_HOUR:
        raise TooManyFilesError(retry_after=int(_HOUR.total_seconds()))


def _describe(content: BinaryIO, media_type: str) -> Content:
    digest, size = sha256(), 0
    content.seek(0)
    for chunk in _chunks(content):
        size += len(chunk)
        if size > LARGEST_FILE:
            raise FileTooLargeError
        digest.update(chunk)
    return Content(digest.hexdigest(), size, media_type)


def _chunks(content: BinaryIO) -> Iterator[bytes]:
    while chunk := content.read(_CHUNK):
        yield chunk
