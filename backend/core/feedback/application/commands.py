import re
from datetime import timedelta
from uuid import UUID

from core.actions.application.command import command
from core.actions.application.context import Context
from core.domain.errors import DomainError
from core.domain.ids import ObjectRef
from core.feedback.application.events import FEEDBACK_SENT
from core.feedback.models import Feedback
from core.feedback.permissions import FEEDBACK_SEND
from core.locks import lock_name

# A path of our panel, without parameters: they may hold what somebody was looking for.
SCREEN = re.compile(r"/(?!/)[A-Za-z0-9/_-]{0,199}")
LONGEST_TEXT = 2000
MOST_IN_AN_HOUR = 60
_HOUR = timedelta(hours=1)


class InvalidFeedbackError(DomainError, code="invalid_feedback"):
    pass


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
    author, now, text = ctx.require_person(), ctx.clock.now(), text.strip()
    if not SCREEN.fullmatch(screen) or not 0 < len(text) <= LONGEST_TEXT:
        raise InvalidFeedbackError
    # why: notes sent at once would all see the same count.
    lock_name(f"feedback:{author.pk}")
    lately = Feedback.objects.filter(author=author, created_at__gt=now - _HOUR)
    if lately.count() >= MOST_IN_AN_HOUR:
        raise TooMuchFeedbackError(retry_after=int(_HOUR.total_seconds()))
    sent = Feedback.objects.create(screen=screen, text=text, author=author, created_at=now)
    ctx.record(FEEDBACK_SENT.name, subject=ObjectRef("feedback", sent.pk))
    return sent.pk
