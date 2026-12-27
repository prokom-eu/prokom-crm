import pytest

from core.domain.ids import new_id
from core.events.domain.actor import Actor, ActorKind, InvalidActorError


@pytest.mark.parametrize(
    "incomplete",
    [
        {"kind": ActorKind.HUMAN},
        {"kind": ActorKind.CUSTOMER},
        {"kind": ActorKind.ANONYMOUS, "id": new_id()},
        {"kind": ActorKind.ANONYMOUS, "automation": "reports.nightly"},
        {"kind": ActorKind.AUTOMATION},
        {"kind": ActorKind.AUTOMATION, "automation": "Nocny raport"},
        {"kind": ActorKind.AUTOMATION, "automation": "reports.nightly", "id": new_id()},
        {"kind": ActorKind.HUMAN, "id": new_id(), "automation": "reports.nightly"},
        {"kind": ActorKind.AGENT, "id": new_id()},
        {"kind": ActorKind.HUMAN, "id": new_id(), "on_behalf_of": new_id()},
    ],
)
def test_actor_that_does_not_say_who_acted_is_refused(incomplete: dict[str, object]) -> None:
    with pytest.raises(InvalidActorError):
        Actor(**incomplete)  # type: ignore[arg-type]  # why: wrong data on purpose


def test_agent_names_the_person_it_works_for() -> None:
    agent, person = new_id(), new_id()

    actor = Actor.agent(agent, on_behalf_of=person)

    assert (actor.kind, actor.id, actor.on_behalf_of) == (ActorKind.AGENT, agent, person)
