from typing import ClassVar

from django.conf import settings
from django.db import models

from core.dataclass.fields import never_for_ai
from core.domain.ids import new_id
from core.permissions.switches import KINDS_WITH_TARGET, SwitchKind


class AccessSwitch(models.Model):
    """A decision about one person. Without a row the role of this person decides."""

    id = never_for_ai(models.UUIDField(primary_key=True, default=new_id, editable=False))
    user = never_for_ai(
        models.ForeignKey(
            settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="access_switches"
        )
    )
    kind = never_for_ai(
        models.CharField(max_length=30, choices=[(kind.value, kind.value) for kind in SwitchKind])
    )
    # Code of the line; empty for the other kinds.
    target = never_for_ai(models.CharField(max_length=50, blank=True))
    enabled = never_for_ai(models.BooleanField())

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["user", "kind", "target"], name="accessswitch_one_per_target"
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(kind__in=sorted(KINDS_WITH_TARGET)) & ~models.Q(target="")
                    | ~models.Q(kind__in=sorted(KINDS_WITH_TARGET)) & models.Q(target="")
                ),
                name="accessswitch_target_matches_kind",
            ),
        ]
