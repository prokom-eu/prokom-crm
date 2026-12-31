from celery import shared_task

from apps.cases.application.schedule import miss_answers
from apps.cases.permissions import CASES_EDIT
from core.actions.application.context import Context
from core.calendar.clock import SystemClock


# why: a round is a few hundred short changes, so minutes mean that something hangs.
@shared_task(name="cases.watch_answers", soft_time_limit=240, time_limit=270)
def watch_answers() -> None:
    miss_answers(Context.for_schedule("cases.answers", granted={CASES_EDIT}, clock=SystemClock()))
