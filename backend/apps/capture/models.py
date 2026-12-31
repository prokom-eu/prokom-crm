from enum import StrEnum
from typing import ClassVar

from django.db import models
from django.db.models import Q

from apps.capture.domain.draft import DraftSource, DraftState
from core.auth.models import StaffUser
from core.dataclass.classes import DataClass
from core.dataclass.fields import confidential, internal
from core.domain.ids import new_id


def _choices(values: type[StrEnum]) -> list[tuple[str, str]]:
    return [(value.value, value.value) for value in values]


class Draft(models.Model):
    """Saved in a few seconds, finished later. It never disappears without a decision."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    text = confidential(models.TextField(blank=True))
    # As it was typed: a wrong number must not stop the draft.
    phone = confidential(models.CharField(max_length=50, blank=True))
    waits_today = internal(models.BooleanField(default=False))
    author = internal(models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="+"))
    # Who is going to finish it.
    holder = internal(models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="+"))
    source = internal(
        models.CharField(max_length=20, choices=_choices(DraftSource), default=DraftSource.PANEL)
    )
    # Of the text, for whoever wants to send it further (docs/10, element 7).
    data_class = internal(
        models.CharField(max_length=20, choices=_choices(DataClass), default=DataClass.CONFIDENTIAL)
    )
    # why empty: how long we keep them is not decided yet (docs/09 §2).
    keep_until = internal(models.DateField(null=True))
    # On the phone, maybe without a network; saved here when the network came back.
    captured_at = internal(models.DateTimeField())
    saved_at = internal(models.DateTimeField())
    state = internal(
        models.CharField(max_length=20, choices=_choices(DraftState), default=DraftState.OPEN)
    )
    # Why it was rejected.
    reason = confidential(models.CharField(max_length=300, blank=True))
    closed_at = internal(models.DateTimeField(null=True))
    closed_by = internal(
        models.ForeignKey(StaffUser, null=True, on_delete=models.PROTECT, related_name="+")
    )
    version = internal(models.PositiveIntegerField(default=1))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(
                    state=DraftState.OPEN, reason="", closed_at__isnull=True, closed_by__isnull=True
                )
                | Q(state=DraftState.REJECTED, closed_at__isnull=False, closed_by__isnull=False)
                & ~Q(reason=""),
                name="draft_closed_is_whole",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["holder", "captured_at"], condition=Q(state="OPEN"), name="draft_to_finish"
            ),
        ]

    def __str__(self) -> str:
        return f"Draft {self.pk}"
