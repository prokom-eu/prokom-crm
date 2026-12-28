"""An event knows how secret its content is, so an exit does not have to guess (docs/05 §3)."""

import pytest
from django.db import IntegrityError, connection, transaction

from core.auth.application.accounts import disable_account
from core.auth.tests.builders import CLOCK, NOW, staff
from core.dataclass.classes import DataClass
from core.domain.ids import new_id
from core.events.application.deliveries import deliver_due
from core.events.application.log import record_event
from core.events.domain.actor import Actor
from core.events.domain.recorded import RecordedEvent
from core.events.models import Event
from core.events.registry import EventType, event_types
from core.events.subscribers import Subscriber, subscribers
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db

PRICED = EventType(
    "example.price.changed",
    version=1,
    fields={
        "name": DataClass.PUBLIC,
        "stage": DataClass.INTERNAL,
        "purchase_price": DataClass.CONFIDENTIAL,
    },
    data_class=DataClass.INTERNAL,
)


def recorded(**parts: dict[str, object]) -> Event:
    event_types.register(PRICED)
    actor = Actor.person(new_id())
    return record_event(
        PRICED.name,
        actor=actor,
        correlation_id=new_id(),
        occurred_at=NOW,
        **parts,  # type: ignore[arg-type]  # why: the names come from the test
    )


@pytest.mark.parametrize(
    ("parts", "expected"),
    [
        ({"after": {"stage": "nowy"}}, "internal"),
        ({"after": {"stage": "nowy", "purchase_price": "90.00"}}, "confidential"),
        ({"before": {"purchase_price": "90.00"}, "after": {"stage": "nowy"}}, "confidential"),
        ({"data": {"purchase_price": "90.00"}}, "confidential"),
        # who did what and when is for the team, also when the content is public or missing
        ({"after": {"name": "Laptop"}}, "internal"),
        ({}, "internal"),
    ],
)
def test_event_is_as_secret_as_what_it_carries(
    parts: dict[str, dict[str, object]], expected: str
) -> None:
    event = recorded(**parts)

    assert Event.objects.get(pk=event.pk).data_class == expected


def test_subscriber_learns_how_secret_the_event_is(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[RecordedEvent] = []
    monkeypatch.setattr(subscribers, "_subscribers", {})
    subscribers.register(
        Subscriber("example.follow", {PRICED.name}, lambda event, _clock: seen.append(event))
    )
    recorded(after={"purchase_price": "90.00"})

    deliver_due(CLOCK)

    assert [event.data_class for event in seen] == [DataClass.CONFIDENTIAL]


def test_history_of_access_is_never_for_ai() -> None:
    owner = staff("szef@example.test", role=Role.OWNER)

    disable_account(staff(), actor=owner, clock=CLOCK)

    assert Event.objects.get(type="account.disabled").data_class == "never_for_ai"


def test_event_saved_by_older_code_is_never_for_ai() -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO core_events_event
                (id, type, schema_version, occurred_at, actor_kind, automation, subject_kind,
                 correlation_id, payload)
            VALUES (%s, 'old.event', 1, %s, 'automation', 'old.code', '', %s, '{}')
            """,
            [new_id(), NOW, new_id()],
        )

    assert Event.objects.get(type="old.event").data_class == "never_for_ai"


def test_class_nobody_knows_is_refused_by_the_database() -> None:
    event = recorded()
    event.pk = new_id()
    event.data_class = "secret"

    with pytest.raises(IntegrityError), transaction.atomic():
        event.save(force_insert=True)
