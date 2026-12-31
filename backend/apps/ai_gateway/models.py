from enum import StrEnum
from typing import ClassVar

from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import Q

from core.auth.models import StaffUser
from core.dataclass.fields import internal
from core.domain.ids import new_id


class CallState(StrEnum):
    STARTED = "STARTED"
    ANSWERED = "ANSWERED"
    FAILED = "FAILED"


class AiCall(models.Model):
    """One question to a model. What was asked and answered is not kept, only about what."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    asked_by = internal(models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="+"))
    # Key of the click, so a repeated one does not pay twice.
    key = internal(models.CharField(max_length=100))
    purpose = internal(models.CharField(max_length=60))
    # "cases.case:<identifier>" for a record, "mail:<name>" for a foreign text.
    sources = internal(ArrayField(models.CharField(max_length=120), default=list, blank=True))
    model = internal(models.CharField(max_length=100))
    state = internal(
        models.CharField(
            max_length=20,
            choices=[(one.value, one.value) for one in CallState],
            default=CallState.STARTED.value,
        )
    )
    tokens_in = internal(models.PositiveIntegerField(default=0))
    tokens_out = internal(models.PositiveIntegerField(default=0))
    # Until the answer comes, the most that the call may cost. It stays so when none comes.
    # why: not `Money`, because one call costs a part of a cent and would count as nothing.
    cost_usd = internal(models.DecimalField(max_digits=12, decimal_places=6))
    started_at = internal(models.DateTimeField())
    finished_at = internal(models.DateTimeField(null=True))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["asked_by", "key"], name="aicall_one_for_one_click"),
            # why: a negative cost would push the limit away.
            models.CheckConstraint(condition=Q(cost_usd__gte=0), name="aicall_cost_not_negative"),
            models.CheckConstraint(
                condition=Q(state=CallState.STARTED.value, finished_at__isnull=True)
                | ~Q(state=CallState.STARTED.value) & Q(finished_at__isnull=False),
                name="aicall_finished_has_a_time",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["started_at"], name="aicall_started_at")
        ]

    def __str__(self) -> str:
        return f"AiCall {self.pk}"
