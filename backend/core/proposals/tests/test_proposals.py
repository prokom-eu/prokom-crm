"""A proposal changes nothing until a person decides about it (docs/10 §5)."""

import pytest
from django.db import IntegrityError, transaction

from core.actions.application.context import Context, HumanOnlyError
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK, NOW, staff
from core.domain.ids import new_id
from core.events.domain.actor import Actor, ActorKind
from core.events.models import Event
from core.feedback.models import Feedback
from core.modules.tests.builders import turn
from core.permissions.application.access import AccessDeniedError
from core.permissions.application.records import RecordDeniedError, visible
from core.permissions.roles import Role
from core.proposals.application.commands import (
    InvalidAuthorError,
    accept_proposal,
    make_proposal,
    reject_proposal,
)
from core.proposals.application.errors import ProposalDecidedError, ProposalModuleOffError
from core.proposals.models import Decision, Proposal
from core.proposals.registry import (
    DuplicateProposableError,
    InvalidProposalError,
    Proposable,
    UnknownProposableError,
    proposables,
)
from core.proposals.tests.builders import (
    BASIS,
    CONTENT,
    EXAMPLE,
    FEEDBACK,
    as_,
    proposal_for,
    register_proposable,
)

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def example(monkeypatch: pytest.MonkeyPatch) -> None:
    register_proposable(monkeypatch)


@pytest.fixture
def anna() -> StaffUser:
    return staff("anna@example.test")


def test_proposal_says_what_would_happen_and_does_not_do_it(anna: StaffUser) -> None:
    proposal = proposal_for(anna)

    assert not Feedback.objects.exists()
    assert (proposal.action, proposal.content) == ("feedback.send", CONTENT)
    assert proposal.preview == "Uwaga: Za małe litery"
    assert (proposal.author, proposal.made_for) == ("example.reader", anna)
    assert (proposal.basis_kind, proposal.basis_id) == (BASIS.kind, BASIS.id)
    assert (proposal.decision, proposal.decided_by) == ("", None)


def test_accepted_proposal_runs_the_action_as_the_person_who_accepted(anna: StaffUser) -> None:
    proposal = proposal_for(anna)

    result = accept_proposal(as_(anna), proposal_id=proposal.pk, corrections={})

    proposal.refresh_from_db()
    done, accepted = Event.objects.order_by("id")[1:]
    assert Feedback.objects.get().pk == result == proposal.result_id
    assert (proposal.decision, proposal.decided_by) == (Decision.ACCEPTED, anna)
    assert proposal.decided_at == NOW
    assert (done.type, done.actor_kind, done.actor_id) == (
        "feedback.sent",
        ActorKind.HUMAN,
        anna.pk,
    )
    assert (accepted.type, accepted.actor_id) == ("proposal.accepted", anna.pk)
    assert (accepted.subject_kind, accepted.subject_id) == ("proposal", proposal.pk)
    # The number they share leads from the record to the proposal behind it.
    assert accepted.correlation_id == done.correlation_id
    assert accepted.payload["data"] == {
        "action": "feedback.send",
        "corrected": [],
        "result_id": str(result),
    }


def test_correction_wins_and_leaves_the_name_of_the_field_in_the_log(anna: StaffUser) -> None:
    proposal = proposal_for(anna)

    accept_proposal(
        as_(anna),
        proposal_id=proposal.pk,
        corrections={"text": "Za duże litery", "screen": CONTENT["screen"]},
    )

    proposal.refresh_from_db()
    event = Event.objects.get(type="proposal.accepted")
    assert Feedback.objects.get().text == "Za duże litery"
    # Both stay: what was proposed, and what the person made of it.
    assert proposal.content == CONTENT
    assert proposal.corrections == {"text": "Za duże litery"}
    assert event.payload["data"]["corrected"] == ["text"]
    assert "litery" not in str(event.payload)


def test_correction_of_a_field_that_does_not_exist_is_refused(anna: StaffUser) -> None:
    proposal = proposal_for(anna)

    with pytest.raises(InvalidProposalError):
        accept_proposal(as_(anna), proposal_id=proposal.pk, corrections={"recipient": "x"})

    proposal.refresh_from_db()
    assert not Feedback.objects.exists()
    assert proposal.decision == ""


def test_rejected_proposal_does_nothing(anna: StaffUser) -> None:
    proposal = proposal_for(anna)

    reject_proposal(as_(anna), proposal_id=proposal.pk)

    proposal.refresh_from_db()
    assert not Feedback.objects.exists()
    assert (proposal.decision, proposal.decided_by) == (Decision.REJECTED, anna)
    assert Event.objects.filter(type="proposal.rejected", actor_id=anna.pk).count() == 1


@pytest.mark.parametrize("decided", ["accept", "reject"])
def test_decision_is_made_once(anna: StaffUser, decided: str) -> None:
    proposal = proposal_for(anna)
    if decided == "accept":
        accept_proposal(as_(anna), proposal_id=proposal.pk, corrections={})
    else:
        reject_proposal(as_(anna), proposal_id=proposal.pk)
    before = Feedback.objects.count()

    with pytest.raises(ProposalDecidedError):
        accept_proposal(as_(anna), proposal_id=proposal.pk, corrections={})
    with pytest.raises(ProposalDecidedError):
        reject_proposal(as_(anna), proposal_id=proposal.pk)

    assert Feedback.objects.count() == before


def test_agent_makes_a_proposal_but_does_not_decide_about_it(anna: StaffUser) -> None:
    agent = Context(
        actor=Actor.agent(new_id(), on_behalf_of=anna.pk),
        user=anna,
        clock=CLOCK,
        idempotency_key="k1",
    )
    made = make_proposal(
        agent, action="feedback.send", content=CONTENT, author="example.agent", basis=BASIS
    )

    with pytest.raises(HumanOnlyError):
        accept_proposal(agent, proposal_id=made, corrections={})
    with pytest.raises(HumanOnlyError):
        reject_proposal(agent, proposal_id=made)

    assert not Feedback.objects.exists()


def test_proposal_of_somebody_else_does_not_exist(anna: StaffUser) -> None:
    proposal, ola = proposal_for(anna), staff("ola@example.test")

    for pk in (proposal.pk, new_id()):
        with pytest.raises(RecordDeniedError):
            accept_proposal(as_(ola), proposal_id=pk, corrections={})
        with pytest.raises(RecordDeniedError):
            reject_proposal(as_(ola), proposal_id=pk)

    assert [*visible(ola, Proposal.objects.all())] == []
    assert not Feedback.objects.exists()


def test_action_beyond_the_rights_of_the_person_is_not_even_proposed(
    anna: StaffUser, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(proposables, "_known", {})
    proposables.register(
        Proposable(
            action="settings.change", module="example", read=FEEDBACK.read, preview=FEEDBACK.preview
        )
    )

    with pytest.raises(AccessDeniedError):
        make_proposal(
            as_(anna), action="settings.change", content=CONTENT, author="a.b", basis=BASIS
        )

    assert not Proposal.objects.exists()


def test_right_lost_after_the_proposal_stops_the_decision(anna: StaffUser) -> None:
    proposal = proposal_for(anna)
    StaffUser.objects.filter(pk=anna.pk).update(role=Role.TIME_ONLY)

    with pytest.raises(AccessDeniedError):
        accept_proposal(as_(anna), proposal_id=proposal.pk, corrections={})

    assert not Feedback.objects.exists()


def test_module_turned_off_stops_new_proposals_and_waiting_ones(anna: StaffUser) -> None:
    waiting = proposal_for(anna)
    turn(EXAMPLE.code, on=False)

    with pytest.raises(ProposalModuleOffError):
        proposal_for(anna)
    with pytest.raises(ProposalModuleOffError):
        accept_proposal(as_(anna), proposal_id=waiting.pk, corrections={})
    # Nothing would happen, so a rejection is still welcome.
    reject_proposal(as_(anna), proposal_id=waiting.pk)

    assert not Feedback.objects.exists()


def test_only_listed_actions_can_be_proposed(anna: StaffUser) -> None:
    """`access.change` exists and the code could name it, but nobody has said it may be proposed."""
    with pytest.raises(UnknownProposableError):
        make_proposal(as_(anna), action="access.change", content={}, author="a.b", basis=BASIS)


def test_author_is_a_code_because_the_log_keeps_it(anna: StaffUser) -> None:
    with pytest.raises(InvalidAuthorError):
        make_proposal(
            as_(anna),
            action="feedback.send",
            content=CONTENT,
            author="Jan 600 000 000",
            basis=BASIS,
        )


def test_second_description_of_one_action_is_refused() -> None:
    proposables.register(FEEDBACK)  # Django may start an app twice.

    with pytest.raises(DuplicateProposableError):
        proposables.register(
            Proposable(
                action="feedback.send", module="other", read=FEEDBACK.read, preview=FEEDBACK.preview
            )
        )


@pytest.mark.parametrize(
    "broken",
    [
        {"decision": "MAYBE"},
        {"decision": Decision.REJECTED},
        {"decided_at": NOW},
        {"result_id": new_id()},
    ],
)
def test_database_refuses_a_half_made_decision(anna: StaffUser, broken: dict[str, object]) -> None:
    proposal = proposal_for(anna)

    with pytest.raises(IntegrityError), transaction.atomic():
        Proposal.objects.filter(pk=proposal.pk).update(**broken)


def test_text_of_the_customer_stays_out_of_the_log_and_of_names(anna: StaffUser) -> None:
    proposal = proposal_for(anna)

    [event] = Event.objects.all()
    assert event.payload == {"data": {"action": "feedback.send", "author": "example.reader"}}
    assert "litery" not in f"{proposal} {proposal!r}"
