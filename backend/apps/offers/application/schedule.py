"""What the time brings. Each offer is a separate action, so one refusal stops no other.

Nothing here sends an offer: a decision that nobody has made in time stays with the owner
(ADR 0016). `apps/offers/tasks.py` calls these functions.
"""

from collections.abc import Callable, Iterable
from uuid import UUID

import structlog
from celery.exceptions import SoftTimeLimitExceeded

from apps.offers.application.commands import (
    expire_offer,
    keep_pdf,
    remind_decision,
    remind_ending,
    remind_sending,
)
from apps.offers.application.errors import (
    NothingToTellError,
    OfferCaseClosedError,
    OfferPdfKeptError,
    OfferStillValidError,
    PdfEngineMissingError,
)
from apps.offers.application.expiring import ending_offers, outdated_offers, unsent_offers
from apps.offers.domain.states import OfferState, OfferStateError
from apps.offers.models import Offer, OfferVersion
from apps.offers.permissions import MODULE
from core.actions.application.context import Context
from core.calendar.business_calendar import company_day
from core.modules.application.queries import is_on

# The rest waits for the next round.
_MOST_AT_ONCE = 500
_MOST_PRINTED = 20

logger = structlog.get_logger(__name__)


def remind_due(ctx: Context) -> None:
    """Decisions that somebody waits for and offers that nobody has sent. For every minute."""
    if _is_turned_off():
        return
    waiting = Offer.objects.filter(state=OfferState.WAITING, answer_due_at__isnull=False)
    in_order = waiting.order_by("answer_due_at").values_list("pk", flat=True)
    _each(in_order[:_MOST_AT_ONCE], lambda pk: remind_decision(ctx, offer_id=pk))
    _each(unsent_offers()[:_MOST_AT_ONCE], lambda pk: remind_sending(ctx, offer_id=pk))


def watch_validity(ctx: Context) -> None:
    """Offers whose last day comes or has passed. For every morning; more often does no harm."""
    if _is_turned_off():
        return
    today = company_day(ctx.clock.now())
    _each(ending_offers(today)[:_MOST_AT_ONCE], lambda pk: remind_ending(ctx, offer_id=pk))
    _each(outdated_offers(today)[:_MOST_AT_ONCE], lambda pk: expire_offer(ctx, offer_id=pk))


def print_sent(ctx: Context) -> None:
    """Files of versions that went out. Also with the module turned off: the data stay complete."""
    missing = OfferVersion.objects.filter(sent_at__isnull=False, pdf=None)
    # The newest first, so a broken one does not hold back what somebody waits for now.
    in_order = missing.order_by("-sent_at").values_list("offer_id", "number")
    for offer_id, number in in_order[:_MOST_PRINTED]:
        try:
            keep_pdf(ctx, offer_id=offer_id, number=number)
        except OfferPdfKeptError:
            # Another worker was first.
            continue
        except PdfEngineMissingError:
            logger.warning("pdf_engine_missing")
            return
        except SoftTimeLimitExceeded:
            raise
        except Exception as error:  # noqa: BLE001 why: as in `_each`
            _log_failure("offer_pdf_failed", offer_id, error)


def _is_turned_off() -> bool:
    # why: hardly anybody can open an offer then. Also when one person tries it out (S121).
    return not is_on(MODULE.code, None)


def _each(offers: Iterable[UUID], act: Callable[[UUID], None]) -> None:
    for offer_id in offers:
        try:
            act(offer_id)
        except (
            NothingToTellError,
            OfferStateError,
            OfferStillValidError,
            OfferCaseClosedError,
        ):
            # Not yet, or somebody has just done something about it.
            continue
        except SoftTimeLimitExceeded:
            raise
        except Exception as error:  # noqa: BLE001 why: a broken offer would be the first in every round and stop all the others
            _log_failure("offer_reminder_failed", offer_id, error)


def _log_failure(what: str, offer_id: UUID, error: Exception) -> None:
    logger.error(what, offer_id=str(offer_id), error=type(error).__name__)
