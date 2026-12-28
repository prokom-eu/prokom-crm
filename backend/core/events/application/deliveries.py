"""Every event reaches every subscriber at least once (docs/03 §5)."""

from datetime import datetime, timedelta
from pathlib import Path
from traceback import extract_tb

import structlog
from celery import current_app
from django.db import connection, transaction

from core.dataclass.classes import DataClass
from core.domain.clock import Clock
from core.domain.ids import ObjectRef
from core.events.domain.actor import Actor, ActorKind
from core.events.domain.backoff import pause_after
from core.events.domain.recorded import RecordedEvent
from core.events.models import Event, EventDelivery
from core.events.subscribers import subscribers

DELIVER_TASK = "core.events.deliver"
# why: a person waits for the answer of the server, and a queue that is alive answers at once.
_IMPATIENT = {"socket_connect_timeout": 1, "socket_timeout": 1, "max_retries": 0}
_WAKE_UP_IS_OLD_AFTER_SECONDS = 60
# why: shorter than the minute after which the schedule asks again, so nothing waits longer.
ROUND = timedelta(seconds=50)

logger = structlog.get_logger(__name__)


def plan_deliveries(event: Event, *, due: datetime) -> None:
    """Saved together with the event, so neither a crash nor a dead queue can lose one."""
    waiting = [
        EventDelivery(event=event, subscriber=one.name, next_attempt_at=due)
        for one in subscribers.of(event.type)
    ]
    if waiting:
        EventDelivery.objects.bulk_create(waiting)
        _wake_worker_after_commit()


def deliver_due(clock: Clock) -> None:
    """What does not fit in one round waits for the next one, so a worker is never held for ever."""
    end = clock.now() + ROUND
    while clock.now() < end and (delivery := _claim(clock)):
        _deliver(delivery, clock)


def _wake_worker_after_commit() -> None:
    # why: once, because an import saves thousands of events and a dead queue delays every request.
    if any(planned is _wake_worker for _, planned, _ in connection.run_on_commit):
        return
    # why: robust, because the change is already saved; the task run every minute will catch up.
    transaction.on_commit(_wake_worker, robust=True)


def _wake_worker() -> None:
    # why: an own connection, because the workers need the ordinary, patient one.
    with current_app.connection_for_write() as queue:
        queue.transport_options = {**(queue.transport_options or {}), **_IMPATIENT}
        current_app.send_task(
            DELIVER_TASK,
            connection=queue,
            retry=False,
            expires=_WAKE_UP_IS_OLD_AFTER_SECONDS,
        )


def _claim(clock: Clock) -> EventDelivery | None:
    """Counts the attempt before it starts: one that kills the worker must not come first again."""
    with transaction.atomic():
        delivery = (
            EventDelivery.objects.select_for_update(skip_locked=True)
            .filter(next_attempt_at__lte=clock.now())
            .order_by("next_attempt_at", "id")
            .first()
        )
        if delivery:
            delivery.attempts += 1
            delivery.next_attempt_at = clock.now() + pause_after(delivery.attempts)
            delivery.save(update_fields=["attempts", "next_attempt_at"])
        return delivery


def _deliver(claimed: EventDelivery, clock: Clock) -> None:
    try:
        with transaction.atomic():
            # why: a reaction longer than the pause is still running, and its lock says so.
            waiting = EventDelivery.objects.select_for_update(skip_locked=True, of=("self",))
            delivery = waiting.select_related("event").filter(pk=claimed.pk).first()
            if delivery is None:
                return
            subscriber = subscribers.get(delivery.subscriber)
            subscriber.react(_as_recorded(delivery.event, subscriber.name), clock)
            delivery.delete()
    except Exception as error:  # noqa: BLE001 why: a mistake of one subscriber must not stop the others
        _log_failure(claimed, error)


def _log_failure(claimed: EventDelivery, error: Exception) -> None:
    place = extract_tb(error.__traceback__)[-1]
    logger.error(
        "event_delivery_failed",
        subscriber=claimed.subscriber,
        event_id=str(claimed.event_id),
        attempts=claimed.attempts,
        # False: the reaction is saved, and only something it left for `on_commit` has failed.
        will_be_repeated=EventDelivery.objects.filter(pk=claimed.pk).exists(),
        # why: without the text and the traceback, because they may hold data of a customer.
        error=type(error).__name__,
        place=f"{Path(place.filename).name}:{place.lineno}",
    )


def _as_recorded(event: Event, subscriber: str) -> RecordedEvent:
    return RecordedEvent(
        id=event.pk,
        type=event.type,
        schema_version=event.schema_version,
        occurred_at=event.occurred_at,
        actor=Actor(
            ActorKind(event.actor_kind), event.actor_id, event.automation, event.on_behalf_of
        ),
        correlation_id=event.correlation_id,
        subject=ObjectRef(event.subject_kind, event.subject_id) if event.subject_id else None,
        customer_id=event.customer_id,
        case_id=event.case_id,
        payload=event.payload,
        data_class=DataClass(event.data_class),
        delivered_to=subscriber,
    )
