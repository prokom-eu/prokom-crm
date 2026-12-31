from enum import StrEnum
from typing import ClassVar

from django.db import models

from apps.offers.domain.pricing import Basis
from apps.offers.domain.states import OfferKind, OfferState
from core.auth.models import StaffUser
from core.dataclass.fields import internal, public
from core.domain.ids import new_id
from core.domain.lines import BusinessLine


def _choices(values: type[StrEnum]) -> list[tuple[str, str]]:
    return [(value.value, value.value) for value in values]


class OfferNumber(models.Model):
    """The last number given in one line and one month."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    line = internal(models.CharField(max_length=20, choices=_choices(BusinessLine)))
    year = internal(models.PositiveSmallIntegerField())
    month = internal(models.PositiveSmallIntegerField())
    last = internal(models.PositiveIntegerField(default=0))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["line", "year", "month"], name="offer_number_counter"),
        ]

    def __str__(self) -> str:
        return f"{self.line} {self.year}/{self.month}: {self.last}"


class Offer(models.Model):
    """One proposal for a customer. What it says is in its versions."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    number = public(models.CharField(max_length=40, unique=True))
    kind = internal(models.CharField(max_length=20, choices=_choices(OfferKind)))
    # why: other apps keep them (docs/03 §3).
    case_id = internal(models.UUIDField())
    customer_id = internal(models.UUIDField(null=True))
    # Copied from the case, where it never changes: it says who sees the offer.
    line = internal(models.CharField(max_length=20, choices=_choices(BusinessLine)))
    state = internal(
        models.CharField(max_length=20, choices=_choices(OfferState), default=OfferState.DRAFT)
    )
    # Counts the saves, so two people do not overwrite each other. Not `OfferVersion.number`.
    version = internal(models.PositiveIntegerField(default=1))
    created_by = internal(models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="+"))
    created_at = internal(models.DateTimeField())

    class Meta:
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["line", "state", "-id"], name="offer_line_state"),
            models.Index(fields=["case_id"], name="offer_of_case"),
        ]

    def __str__(self) -> str:
        return f"Offer {self.pk}"


class OfferVersion(models.Model):
    """What the offer says at a given time. Only the newest one may still change."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    offer = internal(models.ForeignKey(Offer, on_delete=models.PROTECT, related_name="versions"))
    number = public(models.PositiveSmallIntegerField())
    basis = public(models.CharField(max_length=10, choices=_choices(Basis)))
    # Whose name and phone the customer reads.
    issuer = internal(models.ForeignKey(StaffUser, on_delete=models.PROTECT, related_name="+"))
    # The last day on which the customer may still accept it.
    valid_until = public(models.DateField())
    created_at = internal(models.DateTimeField())

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["offer", "number"], name="offer_version_number"),
        ]

    def __str__(self) -> str:
        return f"OfferVersion {self.pk}"
