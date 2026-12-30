from enum import StrEnum
from typing import ClassVar

from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import Q

from apps.tasks.domain.kinds import CommentSource, Origin
from core.auth.models import StaffUser
from core.dataclass.classes import DataClass
from core.dataclass.fields import confidential, internal
from core.domain.ids import new_id
from core.domain.lines import BusinessLine


def _choices(values: type[StrEnum]) -> list[tuple[str, str]]:
    return [(value.value, value.value) for value in values]


def _person(related_name: str = "+") -> models.ForeignKey[StaffUser]:
    return models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name=related_name)


class Attached(models.Model):
    """Belongs to a record of another app, or to nothing."""

    subject_kind = internal(models.CharField(max_length=50, blank=True))
    subject_id = internal(models.UUIDField(null=True))
    # Copied from the subject. The line of a case never changes, and it says who sees this row;
    # without one only the people named here do.
    line = internal(models.CharField(max_length=20, choices=_choices(BusinessLine), blank=True))
    # From the day when the row was added. A case may get another customer later, so for a row of
    # a case ask the case.
    customer_id = internal(models.UUIDField(null=True))
    case_id = internal(models.UUIDField(null=True))

    class Meta:
        abstract = True
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(case_id=None) | ~Q(line=""), name="%(class)s_of_case_has_line"
            ),
            models.CheckConstraint(
                condition=Q(subject_kind="", subject_id=None)
                | ~Q(subject_kind="") & Q(subject_id__isnull=False),
                name="%(class)s_subject_is_whole",
            ),
        ]


class Task(Attached):
    """Who does what, and until when."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    title = confidential(models.CharField(max_length=300))
    assignee = internal(_person("tasks"))
    due_at = internal(models.DateTimeField())
    origin = internal(models.CharField(max_length=20, choices=_choices(Origin)))
    # Empty for a rule.
    created_by = internal(
        models.ForeignKey(StaffUser, null=True, on_delete=models.PROTECT, related_name="+")
    )
    created_at = internal(models.DateTimeField())
    done_at = internal(models.DateTimeField(null=True))
    done_by = internal(
        models.ForeignKey(StaffUser, null=True, on_delete=models.PROTECT, related_name="+")
    )
    version = internal(models.PositiveIntegerField(default=1))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            *Attached.Meta.constraints,
            models.CheckConstraint(
                condition=Q(done_at__isnull=True, done_by__isnull=True)
                | Q(done_at__isnull=False, done_by__isnull=False),
                name="task_done_says_by_whom",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["assignee", "due_at"], condition=Q(done_at__isnull=True), name="task_open"
            ),
            models.Index(
                fields=["case_id"], condition=Q(case_id__isnull=False), name="task_of_case"
            ),
        ]

    def __str__(self) -> str:
        return f"Task {self.pk}"


class Promise(Attached):
    """A word given to the customer. A new date is a new promise, so the old one stays broken."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    text = confidential(models.CharField(max_length=300))
    promised_by = internal(_person("promises"))
    # Empty for a rule. A word may be written down for a colleague, so both names stay.
    created_by = internal(
        models.ForeignKey(StaffUser, null=True, on_delete=models.PROTECT, related_name="+")
    )
    # A person on the side of the customer, when we know who.
    contact_id = internal(models.UUIDField(null=True))
    due_at = internal(models.DateTimeField())
    origin = internal(models.CharField(max_length=20, choices=_choices(Origin)))
    created_at = internal(models.DateTimeField())
    kept_at = internal(models.DateTimeField(null=True))
    kept_by = internal(
        models.ForeignKey(StaffUser, null=True, on_delete=models.PROTECT, related_name="+")
    )

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            *Attached.Meta.constraints,
            models.CheckConstraint(
                condition=Q(kept_at__isnull=True, kept_by__isnull=True)
                | Q(kept_at__isnull=False, kept_by__isnull=False),
                name="promise_kept_says_by_whom",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["promised_by", "due_at"],
                condition=Q(kept_at__isnull=True),
                name="promise_open",
            ),
            models.Index(
                fields=["case_id"], condition=Q(case_id__isnull=False), name="promise_of_case"
            ),
        ]

    def __str__(self) -> str:
        return f"Promise {self.pk}"


class Comment(Attached):
    """What the team writes to each other about a case. Never for the customer."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    author = internal(_person())
    text = confidential(models.TextField())
    source = internal(models.CharField(max_length=20, choices=_choices(CommentSource)))
    mentioned = internal(ArrayField(models.UUIDField(), default=list, blank=True))
    # Of the text, for whoever wants to send it further (docs/10, element 7).
    data_class = internal(
        models.CharField(max_length=20, choices=[(one.value, one.value) for one in DataClass])
    )
    # why empty: how long we keep them is not decided yet (docs/09 §2).
    keep_until = internal(models.DateField(null=True))
    created_at = internal(models.DateTimeField())

    class Meta:
        constraints = Attached.Meta.constraints
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["case_id", "id"], name="comment_of_case"),
        ]

    def __str__(self) -> str:
        return f"Comment {self.pk}"
