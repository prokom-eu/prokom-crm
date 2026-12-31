"""Until when the customer waits, and how much of that time the owner still has (docs/07 §3)."""

from datetime import datetime

from apps.offers.application.rules import LAST_MINUTES, OVERDUE_EVERY, SOON_MINUTES
from apps.offers.domain.countdown import Countdown, Reached, Step
from apps.offers.models import Approval, Offer
from core.settings.application.company import company_calendar
from core.settings.application.queries import current


def reached_step(offer: Offer, question: Approval, now: datetime) -> Reached:
    """An offer without a deadline is never late."""
    if offer.answer_due_at is None:
        return Reached(Step.ASKED)
    countdown = Countdown(
        asked_at=question.asked_at,
        due_at=offer.answer_due_at,
        working=company_calendar().add_working_minutes,
        is_exact=offer.answer_due_is_exact,
        soon=current(SOON_MINUTES),
        last=current(LAST_MINUTES),
        every=OVERDUE_EVERY,
    )
    return countdown.reached(now)


def told_step(question: Approval) -> Reached:
    return Reached(Step(question.told_step), question.told_count)


def tell(question: Approval, reached: Reached) -> None:
    question.told_step, question.told_count = reached.step, reached.count
    question.save()
