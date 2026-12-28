"""From a stream of bytes to a file of a record (docs/05 §9)."""

from collections.abc import Iterator
from hashlib import sha256
from typing import BinaryIO
from unicodedata import category
from uuid import UUID

from django.db import transaction

from config.container import file_storage
from core.actions.application.context import Context
from core.domain.errors import DomainError
from core.domain.ids import ObjectRef
from core.files.application.commands import Content, save_file
from core.files.application.owners import owner_changed_by
from core.files.domain.media import HEAD, media_type_of

LARGEST_FILE = 20 * 1024 * 1024
LONGEST_NAME = 200
_CHUNK = 64 * 1024


class FileTooLargeError(DomainError, code="file_too_large"):
    pass


class InvalidFileNameError(DomainError, code="invalid_file_name"):
    """Too long, or with characters that could cheat a person or a program."""


def add_file(ctx: Context, *, owner: ObjectRef, name: str, content: BinaryIO) -> UUID:
    """The record comes first and the content second, in one transaction.

    So a refused upload leaves nothing on the disk, and a full disk leaves no record. Only a
    failure at the very end leaves a content without a record, and nobody can reach it.
    """
    person = ctx.require_person()
    owner_changed_by(person, owner)
    name = _plain(name)
    media_type = media_type_of(name, content.read(HEAD))
    described = _describe(content, media_type)
    content.seek(0)
    with transaction.atomic():
        file_id = save_file(ctx, owner=owner, name=name, content=described)
        file_storage().save(described.sha256, _chunks(content))
    return file_id


def _plain(name: str) -> str:
    # why: other spaces, e.g. from a Mac, look the same, so nobody would know what to correct.
    plain = "".join(" " if category(sign) == "Zs" else sign for sign in name)
    # why: `isprintable` also refuses characters that turn the direction of the text.
    if not 0 < len(plain) <= LONGEST_NAME or not plain.isprintable() or set(plain) & {"/", "\\"}:
        raise InvalidFileNameError
    return plain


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
