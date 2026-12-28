from dataclasses import dataclass
from uuid import UUID

from core.actions.application.command import command
from core.actions.application.context import Context
from core.domain.ids import ObjectRef
from core.files.application.events import FILE_ADDED
from core.files.application.owners import owner_changed_by
from core.files.models import StoredFile
from core.files.permissions import FILES_USE


@dataclass(frozen=True, slots=True)
class Content:
    """What `core.files.application.adding` has read and put into the storage."""

    sha256: str
    size: int
    media_type: str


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
    """Called only by `add_file`, which checks the content."""
    person = ctx.require_person()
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
