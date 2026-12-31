"""Two clicks at the same moment, and a decision taken on two screens."""

import pytest

from core.auth.tests.builders import staff
from core.feedback.models import Feedback
from core.proposals.application.commands import accept_proposal, reject_proposal
from core.proposals.application.errors import ProposalDecidedError
from core.proposals.tests.builders import as_, proposal_for, register_proposable
from tests.parallel import at_the_same_moment

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture(autouse=True)
def example(monkeypatch: pytest.MonkeyPatch) -> None:
    register_proposable(monkeypatch)


def test_two_screens_accept_one_proposal_once() -> None:
    anna = staff("anna@example.test")
    proposal = proposal_for(anna)

    results = at_the_same_moment(
        *[lambda: accept_proposal(as_(anna), proposal_id=proposal.pk, corrections={})] * 2
    )

    assert Feedback.objects.count() == 1
    assert [type(one) for one in results].count(ProposalDecidedError) == 1


def test_one_click_sent_twice_gives_the_same_record() -> None:
    anna = staff("anna@example.test")
    proposal = proposal_for(anna)

    first, second = at_the_same_moment(
        *[lambda: accept_proposal(as_(anna, "k1"), proposal_id=proposal.pk, corrections={})] * 2
    )

    assert first == second == Feedback.objects.get().pk


def test_accepted_and_rejected_at_once_ends_with_one_decision() -> None:
    anna = staff("anna@example.test")
    proposal = proposal_for(anna)

    results = at_the_same_moment(
        lambda: accept_proposal(as_(anna), proposal_id=proposal.pk, corrections={}),
        lambda: reject_proposal(as_(anna), proposal_id=proposal.pk),
    )

    proposal.refresh_from_db()
    assert [type(one) for one in results].count(ProposalDecidedError) == 1
    assert Feedback.objects.count() == (proposal.decision == "ACCEPTED")
