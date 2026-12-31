"""Until when the customer waits, and how much of that time the owner still has (docs/07 §3)."""

from datetime import date, datetime, timedelta

from apps.offers.application.rules import (
    ENDING_DAYS,
    LAST_MINUTES,
    OVERDUE_EVERY,
    SOON_MINUTES,
    UNSENT_MINUTES,
)
from apps.offers.domain.countdown import Countdown, Reached, Step
from apps.offers.models import Approval, Offer, OfferVersion
from core.calendar.business_calendar import company_day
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


def opens_sending(before: Step, reached: Step) -> dict[str, object]:
    """For the event: nobody has reminded in the last minutes, so this is the first word."""
    is_first = reached is Step.OVERDUE and before not in {Step.LAST, Step.OVERDUE}
    return {"opens_sending": True} if is_first else {}


def is_long_unsent(approval: Approval, now: datetime) -> bool:
    if approval.decided_at is None:
        return False
    return company_calendar().add_working_minutes(approval.decided_at, UNSENT_MINUTES) <= now


def is_ending(version: OfferVersion, today: date) -> bool:
    """Not for an offer that was given for so few days: whoever sent it has just told so."""
    if version.sent_at is None:
        return False
    first_day = version.valid_until - timedelta(days=current(ENDING_DAYS))
    return company_day(version.sent_at) < first_day <= today <= version.valid_until
