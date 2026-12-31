from enum import StrEnum
from typing import ClassVar

from django.db import models
from django.db.models import Q

from apps.capture.domain.draft import DraftSource, DraftState
from core.auth.models import StaffUser
from core.dataclass.classes import DataClass
from core.dataclass.fields import confidential, internal
from core.domain.ids import new_id

_CLOSED = Q(closed_at__isnull=False, closed_by__isnull=False)
_WITHOUT_REASON = Q(reason="")
_WITHOUT_RESULT = Q(result_kind="", result_id__isnull=True)
_WITH_RESULT = ~Q(result_kind="") & Q(result_id__isnull=False)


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
    # None: nothing planned any more, e.g. the person has already been reminded.
    remind_at = internal(models.DateTimeField(null=True))
    # Why it was rejected.
    reason = confidential(models.CharField(max_length=300, blank=True))
    # What it has become: another app keeps it, so there is no foreign key (docs/04 §1).
    # why db_default: the code that still runs during an update does not know this field.
    result_kind = internal(models.CharField(max_length=40, blank=True, db_default=""))
    result_id = internal(models.UUIDField(null=True))
    closed_at = internal(models.DateTimeField(null=True))
    closed_by = internal(
        models.ForeignKey(StaffUser, null=True, on_delete=models.PROTECT, related_name="+")
    )
    version = internal(models.PositiveIntegerField(default=1))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=(
                    Q(state=DraftState.OPEN, closed_at__isnull=True, closed_by__isnull=True)
                    & _WITHOUT_REASON
                    & _WITHOUT_RESULT
                )
                | (Q(state=DraftState.FINISHED) & _CLOSED & _WITHOUT_REASON & _WITH_RESULT)
                | (Q(state=DraftState.REJECTED) & _CLOSED & ~_WITHOUT_REASON & _WITHOUT_RESULT),
                name="draft_closed_is_whole",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["holder", "captured_at"], condition=Q(state="OPEN"), name="draft_to_finish"
            ),
            models.Index(
                fields=["remind_at"],
                condition=Q(state="OPEN", remind_at__isnull=False),
                name="draft_to_remind",
            ),
        ]

    def __str__(self) -> str:
        return f"Draft {self.pk}"


class ReminderHour(models.Model):
    """When one person wants to hear about their drafts. No row means the usual hour."""

    user = internal(
        models.OneToOneField(
            StaffUser, primary_key=True, on_delete=models.CASCADE, related_name="+"
        )
    )
    at = internal(models.TimeField())
