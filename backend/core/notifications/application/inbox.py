"""Messages inside the system (docs/05 §9).

They are not actions: a message follows from an event that is already in the log, and marking it
as read concerns nothing but the person who reads.
"""

from collections.abc import Collection, Iterable
from dataclasses import dataclass
from uuid import UUID

from django.db.models import F, QuerySet
from django.db.models.lookups import IsNull

from core.auth.models import StaffUser
from core.domain.clock import Clock
from core.domain.ids import ObjectRef
from core.events.domain.recorded import RecordedEvent
from core.modules.application.queries import modules_on
from core.modules.registry import modules
from core.notifications.models import Notification

PAGE = 50


@dataclass(frozen=True, slots=True)
class Inbox:
    unread: int
    # The unread ones first, so marking what is on the screen brings the next ones.
    first: list[Notification]


def notify(  # noqa: PLR0913 why: one message, every part of it named
    event: RecordedEvent,
    *,
    recipients: Iterable[StaffUser],
    text: str,
    clock: Clock,
    module: str = "",
    even_disabled: bool = False,
    about: ObjectRef | None = None,
) -> None:
    """Called by a reaction. It chooses people who may see what the text says.

    The text stays readable also after the person has lost the right to the record, so prices,
    secrets and data of a customer do not belong in it: the screen takes them from the record.

    `about` is where the message leads, when the event is about something without a screen of its
    own, e.g. a comment in a case.

    `even_disabled` is for warnings: the person finds them after getting the account back.
    """
    if module:
        # why: a mistyped code would hide the message from everybody, and for good.
        modules.get(module)
    now, subject = clock.now(), about or event.subject
    messages = [
        Notification(
            recipient=person,
            text=text,
            subject_kind=subject.kind if subject else "",
            subject_id=subject.id if subject else None,
            module=module,
            event_id=event.id,
            source=event.delivered_to,
            occurred_at=event.occurred_at,
            created_at=now,
        )
        for person in recipients
        if person.is_active or even_disabled
    ]
    # why: the event may come again; the constraint of the table knows what was already said.
    Notification.objects.bulk_create(messages, ignore_conflicts=True)


def inbox_of(user: StaffUser) -> Inbox:
    mine = _visible_to(user)
    return Inbox(
        unread=mine.filter(read_at=None).count(),
        first=list(mine.order_by(IsNull(F("read_at"), True).desc(), "-created_at", "-id")[:PAGE]),
    )


def mark_read(user: StaffUser, ids: Collection[UUID], *, clock: Clock) -> int:
    """How many are still unread. An identifier of somebody else's message changes nothing."""
    mine = _visible_to(user).filter(read_at=None)
    mine.filter(pk__in=ids).update(read_at=clock.now())
    return mine.count()


def _visible_to(user: StaffUser) -> QuerySet[Notification]:
    return Notification.objects.filter(recipient=user, module__in=["", *modules_on(user)])
