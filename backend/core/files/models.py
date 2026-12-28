from typing import ClassVar

from django.conf import settings
from django.db import models
from django.db.models import Q

from core.dataclass.classes import DataClass
from core.dataclass.fields import confidential, internal, never_for_ai
from core.domain.ids import ObjectRef, new_id
from core.files.domain.media import MediaType


class StoredFile(models.Model):
    """A file of one record. The content lies in the storage, and here is what we know about it."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    owner_kind = internal(models.CharField(max_length=50))
    owner_id = internal(models.UUIDField())
    name = confidential(models.CharField(max_length=200))
    media_type = internal(
        models.CharField(max_length=50, choices=[(one.value, one.value) for one in MediaType])
    )
    size = internal(models.PositiveBigIntegerField())
    # Key in the storage. Two files with the same content share it, so removing one of them must
    # not remove the content.
    sha256 = never_for_ai(models.CharField(max_length=64))
    # Of the whole file; the record it belongs to decides.
    data_class = internal(
        models.CharField(max_length=20, choices=[(one.value, one.value) for one in DataClass])
    )
    added_by = internal(
        models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    )
    added_at = internal(models.DateTimeField())

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(data_class__in=[one.value for one in DataClass]),
                name="storedfile_data_class_is_known",
            )
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["owner_kind", "owner_id"], name="storedfile_of_a_record"),
            models.Index(fields=["added_by", "added_at"], name="storedfile_of_a_person"),
        ]

    @property
    def owner(self) -> ObjectRef:
        return ObjectRef(self.owner_kind, self.owner_id)
