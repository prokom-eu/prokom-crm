from typing import ClassVar

from django.core.serializers.json import DjangoJSONEncoder
from django.db import models
from django.db.models import Q

from core.domain.ids import new_id
from core.events.domain.actor import ActorKind


class Event(models.Model):
    """Something that happened (docs/05 §3). Rows are only added: a trigger refuses the rest.

    There are no foreign keys: the log outlives the records it describes.
    """

    # The application gets no right to change such a table (`core/database_account.py`).
    append_only: ClassVar[bool] = True

    id = models.UUIDField(primary_key=True, default=new_id, editable=False)
    type = models.CharField(max_length=100)
    schema_version = models.PositiveSmallIntegerField()
    occurred_at = models.DateTimeField()
    actor_kind = models.CharField(
        max_length=20, choices=[(kind.value, kind.value) for kind in ActorKind]
    )
    actor_id = models.UUIDField(null=True)
    automation = models.CharField(max_length=60, blank=True)
    on_behalf_of = models.UUIDField(null=True)
    # The same for all events of one action.
    correlation_id = models.UUIDField()
    subject_kind = models.CharField(max_length=50, blank=True)
    subject_id = models.UUIDField(null=True)
    customer_id = models.UUIDField(null=True)
    case_id = models.UUIDField(null=True)
    payload = models.JSONField(encoder=DjangoJSONEncoder, default=dict)

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(actor_kind__in=[kind.value for kind in ActorKind]),
                name="event_actor_kind_is_known",
            ),
            models.CheckConstraint(
                condition=(
                    Q(actor_kind=ActorKind.AUTOMATION, actor_id=None) & ~Q(automation="")
                    | ~Q(actor_kind=ActorKind.AUTOMATION) & Q(automation="")
                ),
                name="event_automation_has_a_name",
            ),
            models.CheckConstraint(
                condition=~Q(actor_kind=ActorKind.AGENT) | Q(on_behalf_of__isnull=False),
                name="event_agent_works_for_somebody",
            ),
            models.CheckConstraint(
                condition=(
                    Q(subject_kind="", subject_id=None)
                    | ~Q(subject_kind="") & Q(subject_id__isnull=False)
                ),
                name="event_subject_is_whole",
            ),
        ]
