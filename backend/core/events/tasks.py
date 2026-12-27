from celery import shared_task

from core.calendar.clock import SystemClock
from core.events.application.deliveries import DELIVER_TASK, deliver_due


@shared_task(name=DELIVER_TASK)
def deliver_events() -> None:
    deliver_due(SystemClock())
