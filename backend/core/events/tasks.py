from celery import shared_task

from core.calendar.clock import SystemClock
from core.events.application.deliveries import DELIVER_TASK, deliver_due


# why: one round takes a minute, so ten mean a reaction that hangs and holds its rows locked.
@shared_task(name=DELIVER_TASK, soft_time_limit=600, time_limit=660)
def deliver_events() -> None:
    deliver_due(SystemClock())
