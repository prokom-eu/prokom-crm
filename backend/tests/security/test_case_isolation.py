"""A case of another line does not exist for this person, and nobody takes a case of somebody else
in a roundabout way (docs/21 §2, step 1.4)."""

import inspect
from collections.abc import Callable
from dataclasses import replace
from uuid import UUID

import pytest

from apps.cases.application import commands, errors, queries
from apps.cases.application.dto import CaseData, CaseFilters
from apps.cases.domain.progress import CaseKind, GateRule, Outcome
from apps.cases.models import Case
from apps.cases.tests.builders import ASKED, CALL, closed, led_by, new_case, reason, stage
from apps.customers.application.commands import edit_customer
from apps.customers.tests.builders import NIP, SHOPS, as_, boss, card, customer, seller
from core.actions.application.context import Context, HumanOnlyError
from core.actions.registry import registry
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK
from core.domain.ids import new_id
from core.domain.lines import BusinessLine
from core.events.domain.actor import Actor
from core.events.models import Event
from core.permissions.application.access import AccessDeniedError
from core.permissions.application.records import RecordDeniedError, visible
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db
OTHER = replace(ASKED, title="Zmieniona")
ACCEPTED = frozenset({GateRule.HAS_ACCEPTED_OFFER, GateRule.HAS_AGREED_DATE})

# Every one of them on a case with an owner; reopening on a closed one.
ON_A_CASE: dict[str, Callable[[Context, UUID], object]] = {
    "cases.assign": lambda ctx, pk: commands.assign_case(
        ctx, case_id=pk, owner_id=ctx.require_person().pk
    ),
    "cases.change_stage": lambda ctx, pk: commands.change_stage(
        ctx, case_id=pk, version=1, stage_id=stage("kwalifikacja").pk
    ),
    "cases.close": lambda ctx, pk: commands.close_case(
        ctx, case_id=pk, version=1, outcome=Outcome.LOST, reason_id=reason().pk
    ),
    "cases.edit": lambda ctx, pk: commands.edit_case(ctx, case_id=pk, version=1, case=OTHER),
    "cases.miss_answer": lambda ctx, pk: commands.miss_answer(ctx, case_id=pk),
    "cases.note_answer": lambda ctx, pk: commands.note_answer(ctx, case_id=pk),
    "cases.reopen": lambda ctx, pk: commands.reopen_case(
        ctx, case_id=pk, version=2, next_step=CALL
    ),
    "cases.set_next_step": lambda ctx, pk: commands.set_next_step(
        ctx, case_id=pk, version=1, next_step=CALL
    ),
    "cases.take": lambda ctx, pk: commands.take_case(ctx, case_id=pk),
}


QUERIES: dict[str, Callable[[StaffUser, UUID], object]] = {
    "case_card": queries.case_card,
    "case_list": lambda user, _pk: queries.case_list(user, CaseFilters()),
    "processes": lambda user, _pk: queries.processes(user),
    "reasons": lambda user, _pk: queries.reasons(user),
    "possible_owners": lambda user, _pk: queries.possible_owners(user),
}


def agent(user: StaffUser) -> Context:
    return Context(actor=Actor.agent(new_id(), on_behalf_of=user.pk), clock=CLOCK, user=user)


def test_every_action_on_a_case_is_in_the_table() -> None:
    names = {action.info.name for action in registry if action.info.name.startswith("cases.")}

    assert names == ON_A_CASE.keys() | {"cases.create"}


@pytest.mark.parametrize("name", ON_A_CASE)
def test_person_of_another_line_changes_nothing(name: str) -> None:
    owner = seller()
    case = closed(owner) if name == "cases.reopen" else led_by(owner)
    outsider = seller(SHOPS, email="sklep@example.test")
    before, events = Case.objects.values().get(pk=case.pk), Event.objects.count()

    with pytest.raises(RecordDeniedError):
        ON_A_CASE[name](as_(outsider), case.pk)
    with pytest.raises(RecordDeniedError):
        ON_A_CASE[name](as_(boss()), new_id())

    assert Case.objects.values().get(pk=case.pk) == before
    assert Event.objects.count() == events


def test_case_of_another_line_cannot_be_read() -> None:
    case = new_case()
    outsider = seller(SHOPS, email="sklep@example.test")
    without_right = seller(email="lada@example.test", role=Role.SHOP)

    for pk in (case.pk, new_id()):
        with pytest.raises(RecordDeniedError):
            queries.case_card(outsider, pk)
    assert queries.case_list(outsider, CaseFilters()).rows == ()
    for ask in QUERIES.values():
        with pytest.raises(AccessDeniedError):
            ask(without_right, case.pk)


def test_every_query_is_in_the_table() -> None:
    names = {
        name
        for name, one in vars(queries).items()
        if inspect.isfunction(one) and one.__module__ == queries.__name__ and name[0] != "_"
    }

    assert names == QUERIES.keys()


def test_list_holds_only_the_lines_of_the_person() -> None:
    mine, _other = new_case(), new_case(SHOPS)

    seen = visible(seller(), Case.objects.all())

    assert [case.pk for case in seen] == [mine.pk]
    assert not visible(seller(BusinessLine.SOFTWARE, email="b@example.test"), seen).exists()


@pytest.mark.parametrize("for_themselves", [True, False])
def test_nobody_takes_a_case_over_by_closing_and_reopening_it(*, for_themselves: bool) -> None:
    owner, colleague = seller(), seller(email="ola@example.test")
    third = seller(email="jan@example.test")
    case = closed(owner)
    new_owner = colleague if for_themselves else third

    with pytest.raises(AccessDeniedError):
        commands.reopen_case(
            as_(colleague), case_id=case.pk, version=2, next_step=CALL, owner_id=new_owner.pk
        )
    commands.reopen_case(as_(colleague), case_id=case.pk, version=2, next_step=CALL)

    case.refresh_from_db()
    assert case.owner == owner


def test_customer_that_the_person_does_not_see_cannot_be_replaced_or_guessed() -> None:
    owner, hidden, seen = seller(), customer(nip=NIP), customer("Hotel (przykład)")
    case = led_by(owner, customer_id=hidden.pk, description="Cztery kamery")
    edit_customer(
        as_(boss()), customer_id=hidden.pk, version=1, card=card(hidden.name, SHOPS, nip=NIP)
    )

    for tried in (seen.pk, hidden.pk, new_id()):
        with pytest.raises(errors.CaseCustomerHiddenError):
            commands.edit_case(
                as_(owner),
                case_id=case.pk,
                version=1,
                case=CaseData(title="Kamery", customer_id=tried),
            )
    # Whether the hidden card has a NIP stays hidden too.
    with pytest.raises(errors.GateClosedError) as refused:
        commands.change_stage(as_(owner), case_id=case.pk, version=1, stage_id=stage("oferta").pk)
    assert refused.value.details == {
        "missing": [{"rule": "HAS_NIP", "message": "Dodaj NIP klienta"}]
    }


def test_yes_of_one_customer_is_not_a_yes_of_another() -> None:
    owner, first, second = seller(), customer(nip=NIP), customer("Hotel (przykład)", nip=NIP)
    case = led_by(owner, customer_id=first.pk, description="Cztery kamery")
    commands.change_stage(
        as_(owner),
        case_id=case.pk,
        version=1,
        stage_id=stage("wdrożenie").pk,
        confirmed=ACCEPTED,
    )

    commands.edit_case(
        as_(owner),
        case_id=case.pk,
        version=2,
        case=CaseData(title="Kamery", description="Cztery", customer_id=second.pk),
    )

    case.refresh_from_db()
    assert case.confirmed == []


def test_reopened_case_asks_again() -> None:
    owner = seller()
    case = closed(owner)
    Case.objects.filter(pk=case.pk).update(confirmed=sorted(ACCEPTED))

    Case.objects.filter(pk=case.pk).update(stage=stage("opieka"))

    commands.reopen_case(as_(owner), case_id=case.pk, version=2, next_step=CALL)

    case.refresh_from_db()
    assert (case.confirmed, case.stage.name) == ([], "kwalifikacja")


def test_new_customer_does_not_inherit_the_stage() -> None:
    owner, first = seller(), customer(nip=NIP)
    case = led_by(owner, customer_id=first.pk, description="Cztery kamery")
    commands.change_stage(
        as_(owner), case_id=case.pk, version=1, stage_id=stage("opieka").pk, confirmed=ACCEPTED
    )
    second = customer("Hotel (przykład)")

    commands.edit_case(
        as_(owner),
        case_id=case.pk,
        version=2,
        case=CaseData(title="Kamery", description="Cztery kamery", customer_id=second.pk),
    )

    case.refresh_from_db()
    assert (case.confirmed, case.stage.name) == ([], "kwalifikacja")


def test_card_added_to_a_case_without_one_keeps_what_was_said() -> None:
    owner = seller()
    case = led_by(owner)
    Case.objects.filter(pk=case.pk).update(confirmed=["HAS_DEPOSIT"])

    commands.edit_case(
        as_(owner),
        case_id=case.pk,
        version=1,
        case=CaseData(title="Kamery", customer_id=customer().pk),
    )

    case.refresh_from_db()
    assert case.confirmed == ["HAS_DEPOSIT"]


def test_agent_only_writes_down_and_plans() -> None:
    owner = seller()
    case = led_by(owner)
    open_to_agents = {
        action.info.name
        for action in registry
        if action.info.name.startswith("cases.") and not action.info.human_only
    }

    assert open_to_agents == {
        "cases.change_stage",
        "cases.create",
        "cases.edit",
        "cases.miss_answer",
        "cases.note_answer",
        "cases.set_next_step",
    }
    # An automation notes the answer after an offer goes out; an agent could only guess.
    with pytest.raises(HumanOnlyError):
        commands.note_answer(agent(owner), case_id=case.pk, answered_at=case.reported_at)
    # Only the clock says that the time has passed.
    with pytest.raises(HumanOnlyError):
        commands.miss_answer(agent(owner), case_id=case.pk)


def test_case_cannot_be_added_to_a_line_of_others() -> None:
    new_case()

    with pytest.raises(RecordDeniedError):
        commands.create_case(
            as_(seller()), line=BusinessLine.SOFTWARE, kind=CaseKind.SALE, case=ASKED
        )
