"""What the schedule of the server does with cases (docs/06 §3)."""

from uuid import UUID

import structlog
from celery.exceptions import SoftTimeLimitExceeded

from apps.cases.application.commands import miss_answer
from apps.cases.application.errors import AnswerNotMissedError, CaseClosedError
from apps.cases.application.work import late_without_answer
from core.actions.application.context import Context

logger = structlog.get_logger(__name__)


def miss_answers(ctx: Context) -> None:
    for case_id in late_without_answer(ctx.clock.now()):
        try:
            miss_answer(ctx, case_id=case_id)
        except AnswerNotMissedError, CaseClosedError:
            # Somebody has just answered, or another worker was first.
            continue
        except SoftTimeLimitExceeded:
            raise
        except Exception as error:  # noqa: BLE001 why: a broken case would be the first in every round and stop all the others
            _log_failure(case_id, error)


def _log_failure(case_id: UUID, error: Exception) -> None:
    logger.error("missed_answer_failed", case_id=str(case_id), error=type(error).__name__)
