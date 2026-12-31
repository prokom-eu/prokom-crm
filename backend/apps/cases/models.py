from enum import StrEnum
from typing import ClassVar

from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Lower

from apps.cases.domain.progress import CaseKind, CaseSource, CaseState, GateRule, Outcome
from apps.cases.domain.screen import CaseLayout, CaseWhose
from core.auth.models import StaffUser
from core.dataclass.fields import confidential, internal
from core.domain.ids import new_id
from core.domain.lines import BusinessLine


def _choices(values: type[StrEnum]) -> list[tuple[str, str]]:
    return [(value.value, value.value) for value in values]


class Pipeline(models.Model):
    """The way of cases of one line and one kind. Data, so changing it needs no programmer."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    line = internal(models.CharField(max_length=20, choices=_choices(BusinessLine)))
    kind = internal(models.CharField(max_length=20, choices=_choices(CaseKind)))
    name = internal(models.CharField(max_length=100))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["line", "kind"], name="pipeline_one_for_line_and_kind"),
        ]

    def __str__(self) -> str:
        return f"Pipeline {self.pk}"


class Stage(models.Model):
    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    pipeline = internal(
        models.ForeignKey(Pipeline, on_delete=models.PROTECT, related_name="stages")
    )
    name = internal(models.CharField(max_length=100))
    position = internal(models.PositiveSmallIntegerField())
    # Nothing comes after it but closing the case.
    is_final = internal(models.BooleanField(default=False))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["pipeline", "position"],
                name="stage_position",
                # why: putting a stage in the middle moves the next ones, one row at a time.
                deferrable=models.Deferrable.DEFERRED,
            ),
        ]

    def __str__(self) -> str:
        return f"Stage {self.pk}"


class StageGate(models.Model):
    """Without this a case does not enter the stage."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    stage = internal(models.ForeignKey(Stage, on_delete=models.CASCADE, related_name="gates"))
    rule = internal(models.CharField(max_length=30, choices=_choices(GateRule)))
    message = internal(models.CharField(max_length=200))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["stage", "rule"], name="stage_gate_once"),
        ]

    def __str__(self) -> str:
        return f"StageGate {self.pk}"


class OutcomeReason(models.Model):
    """Why a case ended this way. One that is no longer used stays with the old cases."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    outcome = internal(models.CharField(max_length=20, choices=_choices(Outcome)))
    name = internal(models.CharField(max_length=100))
    is_active = internal(models.BooleanField(default=True))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["outcome", "name"], name="outcome_reason_once"),
        ]

    def __str__(self) -> str:
        return f"OutcomeReason {self.pk}"


class CaseNumber(models.Model):
    """The last number given in a year."""

    year = internal(models.PositiveSmallIntegerField(primary_key=True))
    last = internal(models.PositiveIntegerField(default=0))

    def __str__(self) -> str:
        return f"{self.year}: {self.last}"


class Case(models.Model):
    """Everything that has to be brought to an end for a customer."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    number = internal(models.CharField(max_length=20, unique=True))
    # why: another app keeps it (docs/03 §3). Empty for a quick offer at the counter.
    customer_id = internal(models.UUIDField(null=True))
    line = internal(models.CharField(max_length=20, choices=_choices(BusinessLine)))
    kind = internal(models.CharField(max_length=20, choices=_choices(CaseKind)))
    stage = internal(models.ForeignKey(Stage, on_delete=models.PROTECT, related_name="cases"))
    title = confidential(models.CharField(max_length=200))
    description = confidential(models.TextField(blank=True))
    estimated_net = confidential(models.DecimalField(max_digits=12, decimal_places=2, null=True))
    source = internal(models.CharField(max_length=20, choices=_choices(CaseSource)))
    # Empty only until somebody takes a new case.
    owner = internal(
        models.ForeignKey(StaffUser, null=True, on_delete=models.PROTECT, related_name="cases")
    )
    next_step = confidential(models.CharField(max_length=300, blank=True))
    next_step_at = internal(models.DateTimeField(null=True))
    # What people have said about the case, e.g. that the offer is accepted.
    confirmed = internal(
        ArrayField(
            models.CharField(max_length=30, choices=_choices(GateRule)), default=list, blank=True
        )
    )
    reported_at = internal(models.DateTimeField())
    # The answer promised to the customer, and the first one given.
    answer_by = internal(models.DateTimeField())
    answered_at = internal(models.DateTimeField(null=True))
    # When the system noticed that the promised time had passed, so it says so only once.
    answer_missed_at = internal(models.DateTimeField(null=True))
    state = internal(
        models.CharField(max_length=20, choices=_choices(CaseState), default=CaseState.OPEN)
    )
    reason = internal(models.ForeignKey(OutcomeReason, null=True, on_delete=models.PROTECT))
    why = confidential(models.CharField(max_length=500, blank=True))
    closed_at = internal(models.DateTimeField(null=True))
    version = internal(models.PositiveIntegerField(default=1))
    created_at = internal(models.DateTimeField())

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(owner__isnull=False, next_step_at__isnull=False) & ~Q(next_step="")
                | Q(
                    owner__isnull=True,
                    next_step_at__isnull=True,
                    next_step="",
                    state=CaseState.OPEN,
                ),
                name="case_has_an_owner_and_a_next_step",
            ),
            models.CheckConstraint(
                condition=Q(state=CaseState.OPEN, reason__isnull=True, closed_at__isnull=True)
                | ~Q(state=CaseState.OPEN) & Q(reason__isnull=False, closed_at__isnull=False),
                name="case_closed_says_why",
            ),
            models.CheckConstraint(
                condition=Q(answered_at__isnull=True) | Q(answered_at__gte=F("reported_at")),
                name="case_answered_after_reported",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["line", "state", "-id"], name="case_line_state"),
            models.Index(fields=["owner", "state"], name="case_owner_state"),
            models.Index(
                fields=["customer_id"], condition=Q(customer_id__isnull=False), name="case_customer"
            ),
            # The schedule asks every few minutes, and almost no case is late.
            models.Index(
                fields=["answer_by"],
                condition=Q(
                    state=CaseState.OPEN, answered_at__isnull=True, answer_missed_at__isnull=True
                ),
                name="case_waits_for_answer",
            ),
        ]

    def __str__(self) -> str:
        # why: this text ends up in logs, and the title may name a person.
        return f"Case {self.pk}"


class SavedView(models.Model):
    """Filters of the cases that one person keeps under a name. Nobody else sees them."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    user = internal(models.ForeignKey(StaffUser, on_delete=models.CASCADE, related_name="+"))
    # Written by hand, so it may name a customer.
    name = confidential(models.CharField(max_length=60))
    layout = internal(models.CharField(max_length=20, choices=_choices(CaseLayout)))
    # Empty: all the lines that the person has.
    line = internal(models.CharField(max_length=20, choices=_choices(BusinessLine), blank=True))
    whose = internal(models.CharField(max_length=20, choices=_choices(CaseWhose)))
    state = internal(models.CharField(max_length=20, choices=_choices(CaseState)))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint("user", Lower("name"), name="saved_view_one_for_a_name"),
        ]

    def __str__(self) -> str:
        return f"SavedView {self.pk}"
