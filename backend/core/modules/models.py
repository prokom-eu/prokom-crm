from typing import ClassVar

from django.conf import settings
from django.db import models

from core.dataclass.fields import never_for_ai
from core.domain.ids import new_id


class ModuleSwitch(models.Model):
    """A module turned on or off. The data of the module stays where it is.

    Who has which module is a decision about access, so no AI model gets it (docs/05 §3).
    """

    id = never_for_ai(models.UUIDField(primary_key=True, default=new_id, editable=False))
    module = never_for_ai(models.CharField(max_length=50))
    # Empty: for the whole company.
    user = never_for_ai(
        models.ForeignKey(
            settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, related_name="+"
        )
    )
    enabled = never_for_ai(models.BooleanField())
    changed_by = never_for_ai(
        models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    )
    changed_at = never_for_ai(models.DateTimeField())

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["module", "user"], nulls_distinct=False, name="moduleswitch_one_per_person"
            )
        ]
