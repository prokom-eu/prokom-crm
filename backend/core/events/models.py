from typing import ClassVar

from django.core.serializers.json import DjangoJSONEncoder
from django.db import models
from django.db.models import Q

from core.dataclass.classes import DataClass
from core.dataclass.fields import internal, never_for_ai
from core.domain.ids import new_id
from core.events.domain.actor import WITHOUT_ACCOUNT, ActorKind

_WITHOUT_ACCOUNT = sorted(kind.value for kind in WITHOUT_ACCOUNT)


class Event(models.Model):
    """Something that happened (docs/05 §3). Rows are only added: a trigger refuses the rest.

    There are no foreign keys: the log outlives the records it describes.
    """

    # The application gets no right to change such a table (`core/database_account.py`).
    append_only: ClassVar[bool] = True

    id = internal(models.UUIDField(primary_key=True, default=new_id, editable=False))
    type = internal(models.CharField(max_length=100))
    schema_version = internal(models.PositiveSmallIntegerField())
    occurred_at = internal(models.DateTimeField())
    actor_kind = internal(
        models.CharField(max_length=20, choices=[(kind.value, kind.value) for kind in ActorKind])
    )
    actor_id = internal(models.UUIDField(null=True))
    automation = internal(models.CharField(max_length=60, blank=True))
    on_behalf_of = internal(models.UUIDField(null=True))
    # The same for all events of one action.
    correlation_id = internal(models.UUIDField())
    subject_kind = internal(models.CharField(max_length=50, blank=True))
    subject_id = internal(models.UUIDField(null=True))
    customer_id = internal(models.UUIDField(null=True))
    case_id = internal(models.UUIDField(null=True))
    # How secret one event is says `data_class`; this field alone is as secret as the worst of them.
    payload = never_for_ai(models.JSONField(encoder=DjangoJSONEncoder, default=dict))
    data_class = internal(
        models.CharField(
            max_length=20,
            choices=[(one.value, one.value) for one in DataClass],
            # why: for events saved before this column and by older code during an update.
            db_default=DataClass.NEVER_FOR_AI.value,
        )
    )

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(actor_kind__in=[kind.value for kind in ActorKind]),
                name="event_actor_kind_is_known",
            ),
            models.CheckConstraint(
                condition=Q(data_class__in=[one.value for one in DataClass]),
                name="event_data_class_is_known",
            ),
            models.CheckConstraint(
                condition=(
                    Q(actor_kind=ActorKind.AUTOMATION.value) & ~Q(automation="")
                    | ~Q(actor_kind=ActorKind.AUTOMATION.value) & Q(automation="")
                ),
                name="event_automation_has_a_name",
            ),
            models.CheckConstraint(
                condition=(
                    Q(actor_kind__in=_WITHOUT_ACCOUNT, actor_id=None)
                    | ~Q(actor_kind__in=_WITHOUT_ACCOUNT) & Q(actor_id__isnull=False)
                ),
                name="event_actor_has_an_account",
            ),
            models.CheckConstraint(
                condition=(
                    Q(actor_kind=ActorKind.AGENT.value, on_behalf_of__isnull=False)
                    | ~Q(actor_kind=ActorKind.AGENT.value) & Q(on_behalf_of=None)
                ),
                name="event_only_agent_works_for_somebody",
            ),
            models.CheckConstraint(
                condition=(
                    Q(subject_kind="", subject_id=None)
                    | ~Q(subject_kind="") & Q(subject_id__isnull=False)
                ),
                name="event_subject_is_whole",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["customer_id", "id"],
                condition=Q(customer_id__isnull=False),
                name="event_timeline_of_a_customer",
            ),
        ]


class EventDelivery(models.Model):
    """An event that a subscriber has not dealt with yet. A finished delivery is removed.

    One row for each pair instead of a pointer "read up to here": a longer transaction may save an
    older event after the pointer has moved past it, and nobody would ever see that event.
    """

    id = never_for_ai(models.UUIDField(primary_key=True, default=new_id, editable=False))
    event = never_for_ai(models.ForeignKey(Event, on_delete=models.PROTECT, related_name="+"))
    subscriber = never_for_ai(models.CharField(max_length=100))
    attempts = never_for_ai(models.PositiveIntegerField(default=0))
    next_attempt_at = never_for_ai(models.DateTimeField())

    class Meta:
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["event", "subscriber"], name="eventdelivery_one_per_subscriber"
            )
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["next_attempt_at", "id"], name="eventdelivery_next")
        ]
