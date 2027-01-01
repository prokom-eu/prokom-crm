from celery import shared_task

from apps.offers.application.schedule import print_sent, remind_due, watch_validity
from apps.offers.permissions import OFFERS_EDIT
from core.actions.application.context import Context
from core.calendar.clock import SystemClock


# why: a round is a few hundred short changes, so minutes mean that something hangs.
@shared_task(name="offers.remind", soft_time_limit=240, time_limit=270)
def remind_about_offers() -> None:
    remind_due(_by_the_clock("offers.reminders"))


@shared_task(name="offers.watch_validity", soft_time_limit=240, time_limit=270)
def watch_offer_validity() -> None:
    watch_validity(_by_the_clock("offers.validity"))


# why: a printout takes a second or two, and a round makes at most twenty.
@shared_task(name="offers.print_sent", soft_time_limit=240, time_limit=270)
def print_sent_offers() -> None:
    print_sent(_by_the_clock("offers.pdf"))


def _by_the_clock(name: str) -> Context:
    return Context.for_schedule(name, granted={OFFERS_EDIT}, clock=SystemClock())
