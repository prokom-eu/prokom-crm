"""Messages inside the system (docs/05 §9).

They are not actions: a message follows from an event that is already in the log, and marking it
as read concerns nothing but the person who reads.
"""

from collections.abc import Collection, Iterable
from dataclasses import dataclass
from uuid import UUID

from django.db.models import QuerySet

from core.auth.models import StaffUser
from core.domain.clock import Clock
from core.events.domain.recorded import RecordedEvent
from core.modules.application.queries import modules_on
from core.notifications.models import Notification

NEWEST = 50


@dataclass(frozen=True, slots=True)
class Inbox:
    unread: int
    newest: list[Notification]


def notify(
    event: RecordedEvent,
    *,
    recipients: Iterable[StaffUser],
    text: str,
    clock: Clock,
    module: str = "",
) -> None:
    """Called by a reaction. It chooses people who may see what the text says.

    The text stays readable also after the person has lost the right to the record, so prices and
    secrets do not belong in it.
    """
    now = clock.now()
    messages = [
        Notification(
            recipient=person,
            text=text,
            subject_kind=event.subject.kind if event.subject else "",
            subject_id=event.subject.id if event.subject else None,
            module=module,
            event_id=event.id,
            source=event.delivered_to,
            created_at=now,
        )
        for person in recipients
        if person.is_active
    ]
    # why: the event may come again; the constraint of the table knows what was already said.
    Notification.objects.bulk_create(messages, ignore_conflicts=True)


def inbox_of(user: StaffUser) -> Inbox:
    mine = _visible_to(user)
    return Inbox(
        unread=mine.filter(read_at=None).count(),
        newest=list(mine.order_by("-created_at", "-id")[:NEWEST]),
    )


def mark_read(user: StaffUser, ids: Collection[UUID], *, clock: Clock) -> int:
    """How many are still unread. An identifier of somebody else's message changes nothing."""
    mine = _visible_to(user).filter(read_at=None)
    mine.filter(pk__in=ids).update(read_at=clock.now())
    return mine.count()


def _visible_to(user: StaffUser) -> QuerySet[Notification]:
    return Notification.objects.filter(recipient=user, module__in=["", *modules_on(user)])
