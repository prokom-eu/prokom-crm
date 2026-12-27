from typing import ClassVar

from django.db import models

from core.domain.ids import new_id


class IdempotencyRecord(models.Model):
    """The result of an action under the key of the caller: a second click gets it back."""

    id = models.UUIDField(primary_key=True, default=new_id, editable=False)
    actor = models.CharField(max_length=120)
    action = models.CharField(max_length=100)
    key = models.CharField(max_length=100)
    # Digest of the input, so the same key with other data is noticed. The data stays out.
    input_digest = models.CharField(max_length=64)
    finished = models.BooleanField(default=False)
    # Only an identifier: the record itself is always read with the present rights of the person.
    result_id = models.UUIDField(null=True)
    created_at = models.DateTimeField()

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["actor", "action", "key"], name="idempotencyrecord_one_per_key"
            )
        ]
