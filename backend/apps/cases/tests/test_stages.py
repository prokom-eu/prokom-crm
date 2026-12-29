"""Moving a case (KA 2 and 6 of step 1.4)."""

import pytest

from apps.cases.application.commands import change_stage
from apps.cases.application.errors import (
    CaseChangedError,
    CaseUnchangedError,
    GateClosedError,
    StageOfOtherProcessError,
)
from apps.cases.domain.progress import GateRule
from apps.cases.models import Case, Stage, StageGate
from apps.cases.tests.builders import led_by, stage
from apps.customers.application.commands import merge_customers
from core.actions.application.context import Context, HumanOnlyError
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK
from core.domain.ids import new_id
from core.domain.lines import BusinessLine
from core.events.domain.actor import Actor
from tests.company import NIP, as_, boss, customer, seller

pytestmark = pytest.mark.django_db
YES = frozenset({GateRule.HAS_ACCEPTED_OFFER, GateRule.HAS_AGREED_DATE})


def move(user: StaffUser, case: Case, to: Stage, *, confirmed: frozenset[GateRule]) -> None:
    case.refresh_from_db()
    change_stage(
        as_(user), case_id=case.pk, version=case.version, stage_id=to.pk, confirmed=confirmed
    )
    case.refresh_from_db()


def test_offer_needs_a_nip_and_a_need() -> None:
    owner = seller()
    case = led_by(owner)

    with pytest.raises(GateClosedError) as refused:
        move(owner, case, stage("oferta"), confirmed=frozenset({GateRule.HAS_NIP}))

    assert refused.value.details["missing"] == [
        {"rule": "HAS_NIP", "message": "Dodaj NIP klienta"},
        {"rule": "HAS_NEED", "message": "Opisz, czego klient potrzebuje"},
    ]
    case.refresh_from_db()
    assert case.stage.name == "zapytanie"


def test_case_with_everything_moves_on() -> None:
    owner = seller()
    case = led_by(owner, customer_id=customer(nip=NIP).pk, description="Cztery kamery")

    move(owner, case, stage("oferta"), confirmed=frozenset())

    assert case.stage.name == "oferta"


def test_what_somebody_confirmed_is_remembered() -> None:
    owner = seller()
    case = led_by(owner, customer_id=customer(nip=NIP).pk, description="Cztery kamery")

    with pytest.raises(GateClosedError):
        move(owner, case, stage("wdrożenie"), confirmed=frozenset())
    move(owner, case, stage("wdrożenie"), confirmed=YES)
    move(owner, case, stage("opieka"), confirmed=frozenset())

    assert case.stage.name == "opieka"
    assert case.confirmed == sorted(YES)


def test_going_back_asks_again_about_the_stages_left() -> None:
    owner = seller()
    case = led_by(owner, customer_id=customer(nip=NIP).pk, description="Cztery kamery")
    move(owner, case, stage("opieka"), confirmed=YES)

    move(owner, case, stage("wdrożenie"), confirmed=frozenset())
    assert case.confirmed == sorted(YES)
    move(owner, case, stage("oferta"), confirmed=YES)

    assert case.confirmed == []
    with pytest.raises(GateClosedError):
        move(owner, case, stage("wdrożenie"), confirmed=frozenset())


def test_customer_without_a_nip_stops_the_offer() -> None:
    owner = seller()
    case = led_by(owner, customer_id=customer().pk, description="Cztery kamery")

    with pytest.raises(GateClosedError) as refused:
        move(owner, case, stage("oferta"), confirmed=frozenset())

    assert refused.value.details["missing"] == [{"rule": "HAS_NIP", "message": "Dodaj NIP klienta"}]


def test_nip_of_the_card_that_stayed_after_a_merge_counts() -> None:
    owner, old, now = seller(), customer(), customer("Watra (przykład)", nip=NIP)
    case = led_by(owner, customer_id=old.pk, description="Cztery kamery")
    merge_customers(as_(boss()), source_id=old.pk, target_id=now.pk)

    move(owner, case, stage("oferta"), confirmed=frozenset())

    assert case.stage.name == "oferta"


def test_only_a_person_confirms() -> None:
    owner = seller()
    case = led_by(owner)
    agent = Context(actor=Actor.agent(new_id(), on_behalf_of=owner.pk), clock=CLOCK, user=owner)

    with pytest.raises(HumanOnlyError):
        change_stage(agent, case_id=case.pk, version=1, stage_id=stage("oferta").pk, confirmed=YES)


def test_stage_belongs_to_the_same_process() -> None:
    owner = seller()
    case = led_by(owner)

    for wrong in (stage("oferta", BusinessLine.SHOPS), Stage(pk=new_id())):
        with pytest.raises(StageOfOtherProcessError):
            move(owner, case, wrong, confirmed=frozenset())
    with pytest.raises(CaseUnchangedError):
        move(owner, case, stage("zapytanie"), confirmed=frozenset())


def test_second_person_moves_what_they_have_seen() -> None:
    owner = seller()
    case = led_by(owner)
    move(owner, case, stage("kwalifikacja"), confirmed=frozenset())

    with pytest.raises(CaseChangedError):
        change_stage(as_(owner), case_id=case.pk, version=1, stage_id=stage("zapytanie").pk)


def test_new_stage_is_only_data() -> None:
    owner = seller()
    case = led_by(owner)
    process = case.stage.pipeline
    added = Stage.objects.create(pipeline=process, name="próba u klienta", position=7)
    StageGate.objects.create(stage=added, rule=GateRule.HAS_DEPOSIT, message="Weź kaucję")
    case.stage = stage("opieka")
    case.save()

    with pytest.raises(GateClosedError) as refused:
        move(owner, case, added, confirmed=frozenset())
    move(owner, case, added, confirmed=frozenset({GateRule.HAS_DEPOSIT}))

    assert refused.value.details["missing"] == [{"rule": "HAS_DEPOSIT", "message": "Weź kaucję"}]
    assert case.stage == added
