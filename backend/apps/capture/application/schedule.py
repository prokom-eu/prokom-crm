"""What the time brings. Each draft is a separate action, so one refusal stops no other."""

from uuid import UUID

import structlog
from celery.exceptions import SoftTimeLimitExceeded

from apps.capture.application.commands import remind
from apps.capture.application.errors import DraftClosedError, NothingToRemindError
from apps.capture.domain.draft import DraftState
from apps.capture.models import Draft
from core.actions.application.context import Context

# The rest waits for the next round.
_MOST_AT_ONCE = 500

logger = structlog.get_logger(__name__)


def remind_due(ctx: Context) -> None:
    due = Draft.objects.filter(state=DraftState.OPEN, remind_at__lte=ctx.clock.now())
    for draft_id in due.order_by("remind_at").values_list("pk", flat=True)[:_MOST_AT_ONCE]:
        try:
            remind(ctx, draft_id=draft_id)
        except DraftClosedError, NothingToRemindError:
            # Somebody has just finished it, or another worker was first.
            continue
        except SoftTimeLimitExceeded:
            raise
        except Exception as error:  # noqa: BLE001 why: a broken draft would be the first in every round and stop all the others
            _log_failure(draft_id, error)


def _log_failure(draft_id: UUID, error: Exception) -> None:
    kind = type(error).__name__
    logger.error("draft_reminder_failed", draft_id=str(draft_id), error=kind)
