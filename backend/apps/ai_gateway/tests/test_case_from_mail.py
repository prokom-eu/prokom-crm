"""Mail, reading, proposal, correction, decision (docs/10 §5; KA1 of step 1.11)."""

from dataclasses import replace

import pytest

from apps.ai_gateway.application.errors import AiAnswerError, AiMayNotSeeError, AiOffError
from apps.ai_gateway.application.mail import propose_case_from_mail
from apps.ai_gateway.models import AiCall
from apps.cases.application.errors import ProcessMissingError
from apps.cases.application.queries import case_card
from core.auth.models import StaffUser
from core.dataclass.classes import DataClass
from core.domain.lines import BusinessLine
from core.events.domain.actor import ActorKind
from core.events.models import Event
from core.modules.tests.builders import turn
from core.permissions.registry import registry as permissions
from core.permissions.roles import Role
from core.proposals.application.commands import accept_proposal, reject_proposal
from core.proposals.application.errors import ProposalModuleOffError
from core.proposals.models import Proposal
from core.proposals.registry import InvalidProposalError
from tests.ai import TEXT, FakeAi, answer, mail
from tests.company import NIP, as_, boss, customer, merged, seller

pytestmark = pytest.mark.django_db


def proposed(user: StaffUser | None = None) -> Proposal:
    made = propose_case_from_mail(as_(user or boss()), mail())
    return Proposal.objects.get(pk=made)


def test_mail_becomes_a_proposal_and_nothing_else(fake_ai: type[FakeAi]) -> None:
    fake_ai.answers = {TEXT: answer(due="2027-02-01")}

    proposal = proposed()

    assert not Event.objects.filter(type__startswith="case.").exists()
    assert (proposal.action, proposal.author) == ("cases.create", "ai_gateway.mail_reader")
    assert (proposal.basis_kind, proposal.basis_id) == ("ai_call", AiCall.objects.get().pk)
    assert proposal.content == {
        "line": "BIZNES",
        "kind": "SALE",
        "title": "Cztery kamery do pensjonatu",
        "description": (
            "Cztery kamery do pensjonatu\nKlient z maila: Pensjonat Zmyślony\n"
            "Termin z maila: 01.02.2027"
        ),
        "customer_id": "",
        "source": "EMAIL",
    }
    assert proposal.preview == (
        "Powstanie sprawa do wzięcia: sprzedaż, linia BIZNES, bez karty klienta, "
        f"„Cztery kamery do pensjonatu”.\nOpis: {proposal.content['description']}"
    )


def test_accepted_proposal_is_a_case_made_by_a_person(fake_ai: type[FakeAi]) -> None:
    proposal = proposed()

    case_id = accept_proposal(
        as_(boss()), proposal_id=proposal.pk, corrections={"title": "Kamery, pensjonat"}
    )

    card = case_card(boss(), case_id)
    created = Event.objects.get(type="case.created")
    accepted = Event.objects.get(type="proposal.accepted")
    assert card.row.title == "Kamery, pensjonat"
    assert card.row.owner_id is None
    assert (created.actor_kind, created.actor_id) == (ActorKind.HUMAN, boss().pk)
    assert (accepted.subject_id, accepted.correlation_id) == (proposal.pk, created.correlation_id)
    assert accepted.payload["data"]["corrected"] == ["title"]
    assert fake_ai.sent


def test_rejected_proposal_leaves_no_case(fake_ai: type[FakeAi]) -> None:
    reject_proposal(as_(boss()), proposal_id=proposed().pk)

    assert not Event.objects.filter(type="case.created").exists()
    assert fake_ai.sent


def test_customer_is_recognised_by_the_whole_nip(fake_ai: type[FakeAi]) -> None:
    fake_ai.answers = {TEXT: answer(nip=NIP)}
    hotel = customer("Hotel Zmyślony", nip=NIP)

    proposal = proposed()
    case_id = accept_proposal(as_(boss()), proposal_id=proposal.pk, corrections={})

    assert proposal.content["customer_id"] == str(hotel.pk)
    assert "klient Hotel Zmyślony" in proposal.preview
    named = case_card(boss(), case_id).row.customer
    assert named
    assert named.id == hotel.pk


def test_two_cards_with_one_nip_leave_the_choice_to_the_person(fake_ai: type[FakeAi]) -> None:
    fake_ai.answers = {TEXT: answer(nip=NIP)}
    customer("Hotel Zmyślony", nip=NIP)
    customer("Hotel Zmyślony 2", nip=NIP)

    assert proposed().content["customer_id"] == ""


def test_customer_of_another_line_is_not_given_away(
    fake_ai: type[FakeAi], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Only the name: the person learns nothing about a card that they do not see."""
    anna = seller()
    known = dict(permissions._permissions)
    known["ai_gateway.use"] = replace(known["ai_gateway.use"], roles={Role(anna.role)})
    monkeypatch.setattr(permissions, "_permissions", known)
    fake_ai.answers = {TEXT: answer(nip=NIP)}
    customer("Sklep Tajemniczy", BusinessLine.SHOPS, nip=NIP)

    proposal = proposed(anna)

    assert proposal.content["customer_id"] == ""
    assert "Tajemniczy" not in f"{proposal.content} {proposal.preview}"


def test_after_a_merge_the_card_that_stayed_is_proposed(fake_ai: type[FakeAi]) -> None:
    fake_ai.answers = {TEXT: answer(nip=NIP)}
    stayed = merged().target_id

    assert proposed().content["customer_id"] == str(stayed)


@pytest.mark.parametrize(
    "wrong",
    [
        {"kind": "GIFT"},
        {"line": ""},
        {"customer_id": "1"},
        {"source": "TV"},
        {"discount": "10"},
        {"title": 7},
    ],
    ids=str,
)
def test_wrong_correction_is_refused_without_quoting_it(
    fake_ai: type[FakeAi], wrong: dict[str, str]
) -> None:
    proposal = proposed()

    with pytest.raises(InvalidProposalError) as caught:
        accept_proposal(as_(boss()), proposal_id=proposal.pk, corrections=wrong)

    assert caught.value.__suppress_context__ or caught.value.__context__ is None
    assert fake_ai.sent


def test_answer_outside_the_form_makes_no_proposal(fake_ai: type[FakeAi]) -> None:
    fake_ai.answers = {TEXT: answer(kind="GIFT")}

    with pytest.raises(AiAnswerError):
        proposed()

    assert not Proposal.objects.exists()


def test_real_mail_waits_for_the_decision(fake_ai: type[FakeAi]) -> None:
    with pytest.raises(AiMayNotSeeError):
        propose_case_from_mail(as_(boss()), mail(data_class=DataClass.CONFIDENTIAL))

    assert fake_ai.sent == []


def test_without_ai_there_is_no_proposal() -> None:
    with pytest.raises(AiOffError):
        propose_case_from_mail(as_(boss()), mail())


def test_person_without_customers_still_gets_a_proposal(
    fake_ai: type[FakeAi], monkeypatch: pytest.MonkeyPatch
) -> None:
    anna = seller()
    known = dict(permissions._permissions)
    known["ai_gateway.use"] = replace(known["ai_gateway.use"], roles={Role(anna.role)})
    known["customers.view"] = replace(known["customers.view"], roles=frozenset())
    monkeypatch.setattr(permissions, "_permissions", known)
    fake_ai.answers = {TEXT: answer(nip=NIP)}
    customer("Hotel Zmyślony", nip=NIP)

    assert proposed(anna).content["customer_id"] == ""


def test_order_at_the_end_of_a_long_mail_shows_in_the_preview(fake_ai: type[FakeAi]) -> None:
    """The title is cut, so a person reading only it would accept the rest without seeing it."""
    fake_ai.answers = {TEXT: answer(need="Kamery " * 40 + "i zwrot zaliczki na inne konto")}

    assert "zwrot zaliczki na inne konto" in proposed().preview


def test_kind_without_stages_has_to_be_corrected_first(fake_ai: type[FakeAi]) -> None:
    fake_ai.answers = {TEXT: answer(kind="REQUEST")}
    proposal = proposed()

    assert proposal.preview.startswith("Najpierw popraw rodzaj")
    with pytest.raises(ProcessMissingError):
        accept_proposal(as_(boss()), proposal_id=proposal.pk, corrections={})
    assert accept_proposal(as_(boss()), proposal_id=proposal.pk, corrections={"kind": "SALE"})


def test_module_of_cases_turned_off_stops_the_mail_before_it_leaves(fake_ai: type[FakeAi]) -> None:
    turn("cases", on=False)

    with pytest.raises(ProposalModuleOffError):
        propose_case_from_mail(as_(boss()), mail())

    assert fake_ai.sent == []
    assert not AiCall.objects.exists()
