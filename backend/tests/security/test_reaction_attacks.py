"""An automation has only the rights that its code lists (docs/03 §5)."""

import pytest
from structlog.testing import capture_logs

from core.actions.application.context import Context
from core.actions.tests.example import ADDED, add_code, codes, context, register_example
from core.auth.tests.builders import CLOCK
from core.domain.clock import Clock
from core.events.application.deliveries import deliver_due
from core.events.domain.recorded import RecordedEvent
from core.events.models import Event
from core.events.subscribers import Subscriber, subscribers

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def example(monkeypatch: pytest.MonkeyPatch) -> None:
    register_example(monkeypatch)
    monkeypatch.setattr(subscribers, "_subscribers", {})


def test_reaction_does_not_inherit_the_rights_of_the_person() -> None:
    def greedy(event: RecordedEvent, clock: Clock) -> None:
        # why: not to its own event, or without the protection the test would never end.
        if event.payload["after"]["name"] == "a":
            add_code(Context.for_reaction(event, granted=set(), clock=clock), name="reaction")

    subscribers.register(Subscriber("example.greedy", {ADDED.name}, greedy))
    add_code(context(), name="a")

    with capture_logs() as logs:
        deliver_due(CLOCK)

    assert codes() == ["a"]
    assert Event.objects.count() == 1
    assert [(entry["error"], entry["will_be_repeated"]) for entry in logs] == [
        ("AccessDeniedError", True)
    ]
