from celery import shared_task

from apps.capture.application.schedule import remind_due
from apps.capture.permissions import CAPTURE_USE
from core.actions.application.context import Context
from core.calendar.clock import SystemClock


# why: a round is a few hundred short changes, so minutes mean that something hangs.
@shared_task(name="capture.remind_about_drafts", soft_time_limit=240, time_limit=270)
def remind_about_drafts() -> None:
    remind_due(
        Context.for_schedule("capture.reminders", granted={CAPTURE_USE}, clock=SystemClock())
    )
