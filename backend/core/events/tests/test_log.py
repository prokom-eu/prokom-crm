from datetime import datetime
from decimal import Decimal

import pytest
from django.db import DatabaseError, IntegrityError, transaction

from core.auth.tests.builders import NOW
from core.domain.clock import NaiveDatetimeError
from core.domain.ids import ObjectRef, new_id
from core.events.application.log import (
    EventOutsideTransactionError,
    UndeclaredFieldsError,
    record_event,
)
from core.events.domain.actor import Actor
from core.events.models import Event
from core.events.registry import UnknownEventTypeError, event_types
from core.events.tests.builders import EXAMPLE, an_event

ACTOR = Actor.person(new_id())


@pytest.fixture(autouse=True)
def example_type() -> None:
    event_types.register(EXAMPLE)


@pytest.mark.django_db
def test_event_tells_who_did_what_and_when() -> None:
    subject = ObjectRef("offer", new_id())
    customer, case, correlation = new_id(), new_id(), new_id()
    agent = Actor.agent(new_id(), on_behalf_of=new_id())

    recorded = record_event(
        EXAMPLE.name,
        actor=agent,
        correlation_id=correlation,
        occurred_at=NOW,
        subject=subject,
        customer_id=customer,
        case_id=case,
        before={"price": Decimal("10.00")},
        after={"price": Decimal("12.50")},
    )

    event = Event.objects.get(pk=recorded.pk)
    assert (event.type, event.schema_version, event.occurred_at) == (EXAMPLE.name, 1, NOW)
    assert (event.actor_kind, event.actor_id, event.on_behalf_of) == (
        "agent",
        agent.id,
        agent.on_behalf_of,
    )
    assert (event.subject_kind, event.subject_id) == (subject.kind, subject.id)
    assert (event.customer_id, event.case_id, event.correlation_id) == (customer, case, correlation)
    assert event.payload == {"before": {"price": "10.00"}, "after": {"price": "12.50"}}


@pytest.mark.django_db
def test_automation_signs_with_its_name() -> None:
    recorded = record_event(
        EXAMPLE.name,
        actor=Actor.automated("reports.nightly"),
        correlation_id=new_id(),
        occurred_at=NOW,
        data={"name": "raport"},
    )

    event = Event.objects.get(pk=recorded.pk)
    assert (event.actor_kind, event.actor_id, event.automation) == (
        "automation",
        None,
        "reports.nightly",
    )
    assert event.payload == {"data": {"name": "raport"}}


@pytest.mark.django_db
@pytest.mark.parametrize("part", ["before", "after", "data"])
def test_field_missing_from_the_definition_is_not_stored(part: str) -> None:
    content = {part: {"name": "x", "purchase_price": "90.00"}}

    with pytest.raises(UndeclaredFieldsError) as refusal:
        record_event(
            EXAMPLE.name,
            actor=ACTOR,
            correlation_id=new_id(),
            occurred_at=NOW,
            **content,  # type: ignore[arg-type]  # why: the name comes from the parameter
        )

    assert refusal.value.details["fields"] == ["purchase_price"]
    assert not Event.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize("hiding", [{"purchase_price": "90.00"}, [{"purchase_price": "90.00"}]])
def test_field_hidden_inside_a_declared_one_is_not_stored(hiding: object) -> None:
    with pytest.raises(UndeclaredFieldsError):
        record_event(
            EXAMPLE.name,
            actor=ACTOR,
            correlation_id=new_id(),
            occurred_at=NOW,
            after={"name": hiding},
        )


@pytest.mark.django_db
def test_event_nobody_defined_is_not_stored() -> None:
    with pytest.raises(UnknownEventTypeError):
        record_event("nobody.knows", actor=ACTOR, correlation_id=new_id(), occurred_at=NOW)


@pytest.mark.django_db
def test_moment_without_a_time_zone_is_refused() -> None:
    with pytest.raises(NaiveDatetimeError):
        record_event(
            EXAMPLE.name,
            actor=ACTOR,
            correlation_id=new_id(),
            occurred_at=datetime(2027, 1, 14, 9, 0),  # noqa: DTZ001 why: the mistake under test
        )


@pytest.mark.django_db(transaction=True)
def test_event_outside_a_transaction_is_refused() -> None:
    with pytest.raises(EventOutsideTransactionError):
        an_event()

    assert not Event.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_event_disappears_together_with_the_change_it_describes() -> None:
    def fail_after_recording() -> None:
        with transaction.atomic():
            an_event()
            raise RuntimeError

    with pytest.raises(RuntimeError):
        fail_after_recording()

    assert not Event.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize(
    "broken",
    [
        {"actor_kind": "automation"},
        {"actor_kind": "human", "automation": "reports.nightly"},
        {"actor_kind": "automation", "automation": "reports.nightly", "actor_id": new_id()},
        {"actor_kind": "agent", "actor_id": new_id()},
        {"actor_kind": "agent", "on_behalf_of": new_id()},
        {"actor_kind": "human"},
        {"actor_kind": "customer"},
        {"actor_kind": "anonymous", "actor_id": new_id()},
        {"actor_kind": "human", "actor_id": new_id(), "on_behalf_of": new_id()},
        {"actor_kind": "human", "actor_id": new_id(), "subject_kind": "offer"},
        {"actor_kind": "robot", "actor_id": new_id()},
    ],
)
def test_database_refuses_an_event_that_does_not_add_up(broken: dict[str, object]) -> None:
    row = {"type": "a.b", "schema_version": 1, "occurred_at": NOW, "correlation_id": new_id()}

    with pytest.raises(IntegrityError), transaction.atomic():
        Event.objects.create(**row, **broken)


@pytest.mark.django_db
def test_saving_an_event_again_is_refused() -> None:
    event = an_event()
    event.type = "forged.event"

    with pytest.raises(DatabaseError), transaction.atomic():
        event.save()
