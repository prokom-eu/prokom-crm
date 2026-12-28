from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from django.db.models import Count, Sum

from core.actions.application.command import command
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.domain.errors import DomainError
from core.domain.ids import ObjectRef
from core.files.application.events import FILE_ADDED
from core.files.application.owners import owner_changed_by
from core.files.models import StoredFile
from core.files.permissions import FILES_USE
from core.locks import lock_name

# why: a whole installation is well over a hundred photos; a stolen session wants thousands.
MOST_IN_AN_HOUR = 300
MOST_BYTES_IN_AN_HOUR = 2 * 1024**3
_HOUR = timedelta(hours=1)


@dataclass(frozen=True, slots=True)
class Content:
    """What `core.files.application.adding` has read and put into the storage."""

    sha256: str
    size: int
    media_type: str


class TooManyFilesError(DomainError, code="too_many_files"):
    pass


@command(
    name="files.add",
    description="Dodaje plik do rekordu",
    permission=FILES_USE,
    emits=FILE_ADDED.name,
    idempotent=True,
    # why: whoever names a content gets it, so the name must come from us and not from a model.
    human_only=True,
)
def save_file(ctx: Context, *, owner: ObjectRef, name: str, content: Content) -> UUID:
    """Called only by `add_file`, which checks the content and stores it in this transaction."""
    person = ctx.require_person()
    _require_allowance(person, content.size, ctx.clock.now())
    file = StoredFile.objects.create(
        owner_kind=owner.kind,
        owner_id=owner.id,
        name=name,
        media_type=content.media_type,
        size=content.size,
        sha256=content.sha256,
        data_class=owner_changed_by(person, owner).data_class,
        added_by=person,
        added_at=ctx.clock.now(),
    )
    ctx.record(
        FILE_ADDED.name,
        subject=ObjectRef("file", file.pk),
        data={
            "owner_kind": owner.kind,
            "owner_id": owner.id,
            "media_type": content.media_type,
            "size": content.size,
        },
    )
    return file.pk


def _require_allowance(person: StaffUser, size: int, now: datetime) -> None:
    # why: uploads sent at once would all see the same count.
    lock_name(f"files:{person.pk}")
    lately = StoredFile.objects.filter(added_by=person, added_at__gt=now - _HOUR).aggregate(
        files=Count("pk"), size=Sum("size", default=0)
    )
    if lately["files"] >= MOST_IN_AN_HOUR or lately["size"] + size > MOST_BYTES_IN_AN_HOUR:
        raise TooManyFilesError(retry_after=int(_HOUR.total_seconds()))
