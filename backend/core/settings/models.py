from typing import ClassVar

from django.conf import settings
from django.db import models
from django.db.models import F, Q

from core.dataclass.fields import confidential, internal
from core.domain.ids import new_id


class Setting(models.Model):
    """One value and the time when it was valid: from `valid_from`, before `valid_to`."""

    # The application may add an entry and close it, and nothing more (`core/database_account.py`).
    only_change = "valid_to"

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    key = internal(models.CharField(max_length=100))
    # As secret as the worst of them, e.g. a threshold of profit.
    value = confidential(models.JSONField())
    valid_from = internal(models.DateTimeField())
    # Empty: valid now.
    valid_to = internal(models.DateTimeField(null=True))
    changed_by = internal(
        models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    )

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["key"], condition=Q(valid_to=None), name="setting_one_valid_value"
            ),
            models.CheckConstraint(
                condition=Q(valid_to=None) | Q(valid_to__gte=F("valid_from")),
                name="setting_ends_after_it_starts",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["key", "valid_from"], name="setting_history")
        ]
