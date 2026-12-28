from typing import ClassVar

from django.conf import settings
from django.db import models
from django.db.models import Q

from core.dataclass.fields import never_for_ai
from core.domain.ids import new_id


class Notification(models.Model):
    """A message for one person about one event. Private like a letter, so no AI model gets it."""

    id = never_for_ai(models.UUIDField(primary_key=True, default=new_id, editable=False))
    recipient = never_for_ai(
        models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    )
    text = never_for_ai(models.TextField())
    # What to open after a click, e.g. a case.
    subject_kind = never_for_ai(models.CharField(max_length=50, blank=True))
    subject_id = never_for_ai(models.UUIDField(null=True))
    # Empty for the core, which cannot be turned off.
    module = never_for_ai(models.CharField(max_length=50, blank=True))
    # The event and the reaction to it. Delivered again, the event does not tell twice.
    event_id = never_for_ai(models.UUIDField())
    source = never_for_ai(models.CharField(max_length=100))
    # When it happened; the queue may have told about it much later.
    occurred_at = never_for_ai(models.DateTimeField())
    created_at = never_for_ai(models.DateTimeField())
    read_at = never_for_ai(models.DateTimeField(null=True))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["event_id", "source", "recipient"], name="notification_tells_once"
            )
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["recipient", "-created_at"], name="notification_newest"),
            models.Index(
                fields=["recipient"], condition=Q(read_at=None), name="notification_unread"
            ),
        ]
