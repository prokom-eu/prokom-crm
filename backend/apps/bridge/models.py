from typing import ClassVar

from django.db import models
from django.db.models import Q

from core.dataclass.fields import internal, never_for_ai
from core.domain.ids import new_id

# Foreign keys here have no index of their own: each starts a wider one from `Meta`.


class BridgeClient(models.Model):
    """One computer in the company with the program installed."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    name = internal(models.CharField(max_length=100, unique=True))
    # None until somebody issues the first token.
    token_digest = never_for_ai(models.CharField(max_length=64, null=True, unique=True))
    # The digest stays, so the log can say whose old token somebody is still using.
    token_withdrawn_at = internal(models.DateTimeField(null=True))
    last_seen_at = internal(models.DateTimeField(null=True))
    program_version = internal(models.CharField(max_length=20, blank=True, default=""))
    created_at = internal(models.DateTimeField())


class BatchState(models.TextChoices):
    ACCEPTED = "accepted"
    REFUSED = "refused"


class Batch(models.Model):
    """One delivery. The number given by the program tells a repeated one."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    client = internal(
        models.ForeignKey(
            BridgeClient, on_delete=models.PROTECT, related_name="batches", db_index=False
        )
    )
    number = internal(models.UUIDField())
    kind = internal(models.CharField(max_length=40))
    format_version = internal(models.PositiveIntegerField())
    size = internal(models.PositiveIntegerField())
    # why: the program repeats a batch whose answer got lost, and we must know it is the same one.
    content_digest = never_for_ai(models.CharField(max_length=64))
    state = internal(models.CharField(max_length=10, choices=BatchState))
    # Code of the error; empty for an accepted one.
    problem = internal(models.CharField(max_length=60, blank=True, default=""))
    # The clock of the program may be ahead, so this is never later than `received_at`.
    read_at = internal(models.DateTimeField())
    received_at = internal(models.DateTimeField())

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["client", "number"], name="batch_comes_once"),
            models.CheckConstraint(
                condition=Q(state=BatchState.ACCEPTED, problem="")
                | (Q(state=BatchState.REFUSED) & ~Q(problem="")),
                name="batch_refused_says_why",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["client", "kind", "read_at"], name="batch_last_of_a_kind"),
        ]


class StagedRecord(models.Model):
    """A record that waits for the app that will decide what to do with it."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    batch = internal(
        models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="records", db_index=False)
    )
    kind = internal(models.CharField(max_length=40))
    # Number of the row in Subiekt or SeKaFi.
    source_id = internal(models.CharField(max_length=100))
    # why: a raw copy of another system; which of its fields are safe says only the target app.
    content = never_for_ai(models.JSONField())
    content_digest = never_for_ai(models.CharField(max_length=64))

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["batch", "source_id"], name="stagedrecord_once_a_batch")
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["kind", "source_id"], name="stagedrecord_of_a_source"),
        ]


class TokenRefusal(models.Model):
    """Somebody knocked with a wrong or withdrawn token. One entry stands for many attempts."""

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    # None: a token that we have never issued or that has been replaced.
    client = internal(
        models.ForeignKey(
            BridgeClient, null=True, on_delete=models.CASCADE, related_name="+", db_index=False
        )
    )
    refused_at = internal(models.DateTimeField())

    class Meta:
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["client", "refused_at"], name="tokenrefusal_last"),
        ]
