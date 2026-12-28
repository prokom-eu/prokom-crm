from datetime import timedelta
from uuid import UUID

from core.actions.application.command import command
from core.actions.application.context import Context
from core.domain.errors import DomainError
from core.domain.ids import ObjectRef
from core.feedback.application.events import FEEDBACK_SENT
from core.feedback.models import Feedback
from core.feedback.permissions import FEEDBACK_SEND

MOST_IN_AN_HOUR = 60
_HOUR = timedelta(hours=1)


class TooMuchFeedbackError(DomainError, code="too_much_feedback"):
    pass


@command(
    name="feedback.send",
    description="Zapisuje uwagę o ekranie",
    permission=FEEDBACK_SEND,
    emits=FEEDBACK_SENT.name,
    idempotent=True,
    # why: it is the voice of the team; a model would only drown it.
    human_only=True,
)
def send_feedback(ctx: Context, *, screen: str, text: str) -> UUID:
    author, now = ctx.require_person(), ctx.clock.now()
    lately = Feedback.objects.filter(author=author, created_at__gt=now - _HOUR)
    if lately.count() >= MOST_IN_AN_HOUR:
        raise TooMuchFeedbackError(retry_after=int(_HOUR.total_seconds()))
    sent = Feedback.objects.create(screen=screen, text=text, author=author, created_at=now)
    ctx.record(FEEDBACK_SENT.name, subject=ObjectRef("feedback", sent.pk))
    return sent.pk
