from typing import ClassVar

from django.db import models

from core.dataclass.fields import internal, never_for_ai
from core.domain.ids import new_id


class IdempotencyRecord(models.Model):
    """The result of an action under the key of the caller: a second click gets it back."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    actor = internal(models.CharField(max_length=120))
    action = internal(models.CharField(max_length=100))
    key = internal(models.CharField(max_length=100))
    # Digest of the input, so the same key with other data is noticed. The data stays out.
    input_digest = never_for_ai(models.CharField(max_length=64))
    finished = internal(models.BooleanField(default=False))
    # Only an identifier: the record itself is always read with the present rights of the person.
    result_id = internal(models.UUIDField(null=True))
    created_at = internal(models.DateTimeField())

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["actor", "action", "key"], name="idempotencyrecord_one_per_key"
            )
        ]
