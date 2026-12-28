from typing import ClassVar

from django.conf import settings
from django.db import models

from core.dataclass.fields import internal
from core.domain.ids import new_id


class ModuleSwitch(models.Model):
    """A module turned on or off. The data of the module stays where it is."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    module = internal(models.CharField(max_length=50))
    # Empty: for the whole company.
    user = internal(
        models.ForeignKey(
            settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, related_name="+"
        )
    )
    enabled = internal(models.BooleanField())
    changed_by = internal(
        models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    )
    changed_at = internal(models.DateTimeField())

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["module", "user"], nulls_distinct=False, name="moduleswitch_one_per_person"
            )
        ]
