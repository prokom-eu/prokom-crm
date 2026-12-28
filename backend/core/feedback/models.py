from typing import ClassVar

from django.conf import settings
from django.db import models

from core.dataclass.fields import confidential, internal
from core.domain.ids import new_id


class Feedback(models.Model):
    """What somebody thinks about a screen, written on that screen."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    # Path only: parameters of the address may hold what somebody was looking for. A path still
    # leads to a record, so it is no less private than the text.
    screen = confidential(models.CharField(max_length=200))
    # People describe what they see, so it may name a customer.
    text = confidential(models.TextField())
    author = internal(
        models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    )
    created_at = internal(models.DateTimeField())

    class Meta:
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["author", "created_at"], name="feedback_of_a_person"),
        ]
