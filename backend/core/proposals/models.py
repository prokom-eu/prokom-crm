from enum import StrEnum
from typing import ClassVar

from django.db import models
from django.db.models import Q

from core.auth.models import StaffUser
from core.dataclass.fields import confidential, internal
from core.domain.ids import new_id


class Decision(StrEnum):
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"


_NOT_DECIDED = Q(decision="", decided_by__isnull=True, decided_at__isnull=True)
_DECIDED = Q(
    decision__in=[one.value for one in Decision], decided_by__isnull=False, decided_at__isnull=False
)


class Proposal(models.Model):
    """What an automation or an agent would do, waiting for a person (docs/10 §2, element 9)."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    # Name from the registry of actions, e.g. "cases.create".
    action = internal(models.CharField(max_length=100))
    # Code of the automation or of the agent that worked it out.
    author = internal(models.CharField(max_length=60))
    # The person with whose rights it was made, and who decides.
    made_for = internal(models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="+"))
    # What it rests on, e.g. one question to a model.
    basis_kind = internal(models.CharField(max_length=50))
    basis_id = internal(models.UUIDField())
    # Never changes: together with `corrections` it says how good the proposal was.
    content = confidential(models.JSONField())
    preview = confidential(models.TextField())
    made_at = internal(models.DateTimeField())
    decision = internal(
        models.CharField(
            max_length=20, blank=True, choices=[(one.value, one.value) for one in Decision]
        )
    )
    decided_by = internal(
        models.ForeignKey(StaffUser, null=True, on_delete=models.PROTECT, related_name="+")
    )
    decided_at = internal(models.DateTimeField(null=True))
    # New values of the fields that the person has changed.
    corrections = confidential(models.JSONField(default=dict))
    # The record that the accepted action has made.
    result_id = internal(models.UUIDField(null=True))
    # It may name a customer, so one day it has to go (docs/09 §2). Empty until the term is set.
    keep_until = internal(models.DateField(null=True))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=_NOT_DECIDED | _DECIDED, name="proposal_decided_whole"
            ),
            models.CheckConstraint(
                condition=Q(decision=Decision.ACCEPTED.value, result_id__isnull=False)
                | ~Q(decision=Decision.ACCEPTED.value) & Q(result_id__isnull=True),
                name="proposal_result_only_when_accepted",
            ),
        ]

    def __str__(self) -> str:
        # why: this text ends up in logs, and the content may name a customer.
        return f"Proposal {self.pk}"
