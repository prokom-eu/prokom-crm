"""What the time brings. Each offer is a separate action, so one refusal stops no other.

Nothing here sends an offer: a decision that nobody has made in time stays with the owner
(ADR 0016). Nothing calls it by the clock yet; docs/16, S107.
"""

from uuid import UUID

import structlog
from celery.exceptions import SoftTimeLimitExceeded

from apps.offers.application.commands import remind_decision
from apps.offers.application.errors import NothingToTellError, OfferCaseClosedError
from apps.offers.domain.states import OfferState, OfferStateError
from apps.offers.models import Offer
from core.actions.application.context import Context

# The rest waits for the next round.
_MOST_AT_ONCE = 500

logger = structlog.get_logger(__name__)


def remind_due(ctx: Context) -> None:
    """Meant for every minute."""
    waiting = Offer.objects.filter(state=OfferState.WAITING, answer_due_at__isnull=False)
    for offer_id in waiting.order_by("answer_due_at").values_list("pk", flat=True)[:_MOST_AT_ONCE]:
        try:
            remind_decision(ctx, offer_id=offer_id)
        except NothingToTellError, OfferStateError, OfferCaseClosedError:
            # Not yet, or somebody has just decided, or nobody waits any more.
            continue
        except SoftTimeLimitExceeded:
            raise
        except Exception as error:  # noqa: BLE001 why: a broken offer would be the first in every round and stop all the others
            _log_failure(offer_id, error)


def _log_failure(offer_id: UUID, error: Exception) -> None:
    logger.error("offer_reminder_failed", offer_id=str(offer_id), error=type(error).__name__)
