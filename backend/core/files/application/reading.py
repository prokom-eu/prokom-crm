from collections.abc import Collection
from typing import BinaryIO
from uuid import UUID

from config.container import file_storage
from core.auth.models import StaffUser
from core.files.application.owners import owner_seen_by
from core.files.models import StoredFile
from core.permissions.application.records import RecordDeniedError


def open_file(user: StaffUser, file_id: UUID) -> tuple[StoredFile, BinaryIO]:
    """The rights are the present ones: whoever lost the record has lost its files too."""
    file = StoredFile.objects.filter(pk=file_id).first()
    if file is None:
        raise RecordDeniedError
    owner_seen_by(user, file.owner)
    return file, file_storage().open(file.sha256)


def files_of(kind: str, records: Collection[UUID]) -> dict[UUID, list[StoredFile]]:
    """Files of records that the person has already been allowed to see, from the oldest."""
    found: dict[UUID, list[StoredFile]] = {}
    for file in StoredFile.objects.filter(owner_kind=kind, owner_id__in=records).order_by("pk"):
        found.setdefault(file.owner_id, []).append(file)
    return found
