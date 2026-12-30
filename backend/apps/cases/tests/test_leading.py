"""Taking, giving away, answering and closing a case (KA 1 and 3 of step 1.4)."""

from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction

from apps.cases.application import commands, errors
from apps.cases.application.dto import CaseData, NextStep
from apps.cases.application.writing import FIRST_STEP
from apps.cases.domain.progress import CaseState, Outcome
from apps.cases.models import Case, OutcomeReason
from apps.cases.tests.builders import ASKED, CALL, at, closed, led_by, new_case, reason
from apps.customers.application.commands import edit_customer, merge_customers
from core.auth.application.accounts import disable_account
from core.auth.tests.builders import CLOCK, NOW
from core.domain.ids import new_id
from core.domain.lines import BusinessLine
from core.events.models import Event
from core.permissions.application.access import AccessDeniedError
from core.permissions.application.records import RecordDeniedError
from core.permissions.roles import Role
from tests.company import as_, boss, card, customer, seller

pytestmark = pytest.mark.django_db
LATER = NextStep("Wyślij ofertę", NOW + timedelta(days=3))


def test_who_takes_a_case_answers_the_customer_first() -> None:
    person, case = seller(), new_case()

    commands.take_case(as_(person), case_id=case.pk)

    case.refresh_from_db()
    assert case.owner == person
    assert (case.next_step, case.next_step_at) == (FIRST_STEP, case.answer_by)


def test_second_person_learns_who_was_first() -> None:
    first, second, case = seller(), seller(email="ola@example.test"), new_case()
    commands.take_case(as_(first), case_id=case.pk)

    with pytest.raises(errors.CaseTakenError) as refused:
        commands.take_case(as_(second), case_id=case.pk)

    assert refused.value.details == {"owner": first.full_name}
    with pytest.raises(errors.CaseUnchangedError):
        commands.take_case(as_(first), case_id=case.pk)


def test_case_of_another_line_is_not_there() -> None:
    case = new_case()

    with pytest.raises(RecordDeniedError):
        commands.take_case(as_(seller(BusinessLine.SHOPS)), case_id=case.pk)
    with pytest.raises(RecordDeniedError):
        commands.take_case(as_(boss()), case_id=new_id())


def test_owner_gives_the_case_away_and_the_plan_stays() -> None:
    owner, other = seller(), seller(email="ola@example.test")
    case = led_by(owner)

    commands.assign_case(as_(owner), case_id=case.pk, owner_id=other.pk)

    case.refresh_from_db()
    assert (case.owner, case.next_step) == (other, CALL.text)


def test_case_of_somebody_else_moves_only_the_owner_of_the_system() -> None:
    owner, other = seller(), seller(email="ola@example.test")
    case, untaken = led_by(owner), new_case()

    for one in (case, untaken):
        with pytest.raises(AccessDeniedError):
            commands.assign_case(as_(other), case_id=one.pk, owner_id=other.pk)
        commands.assign_case(as_(boss()), case_id=one.pk, owner_id=other.pk)

    untaken.refresh_from_db()
    assert untaken.next_step == FIRST_STEP


def test_new_owner_has_to_see_the_case() -> None:
    owner = seller()
    case = led_by(owner)
    outsiders = (
        seller(BusinessLine.SHOPS, email="sklep@example.test").pk,
        # Has the line, but no right to cases.
        seller(email="lada@example.test", role=Role.SHOP).pk,
        new_id(),
    )

    for outsider in outsiders:
        with pytest.raises(errors.CaseOwnerWithoutAccessError):
            commands.assign_case(as_(owner), case_id=case.pk, owner_id=outsider)
    with pytest.raises(errors.CaseUnchangedError):
        commands.assign_case(as_(owner), case_id=case.pk, owner_id=owner.pk)
    case.refresh_from_db()
    assert case.owner == owner


def test_next_step_always_has_a_text_and_a_time_ahead() -> None:
    owner = seller()
    case = led_by(owner)

    with pytest.raises(errors.CaseNextStepMissingError):
        commands.set_next_step(
            as_(owner), case_id=case.pk, version=1, next_step=NextStep("", LATER.at)
        )
    with pytest.raises(errors.CaseNextStepInThePastError):
        commands.set_next_step(
            as_(owner), case_id=case.pk, version=1, next_step=NextStep("Zadzwoń", NOW)
        )
    commands.set_next_step(as_(owner), case_id=case.pk, version=1, next_step=LATER)
    with pytest.raises(errors.CaseChangedError):
        commands.set_next_step(as_(owner), case_id=case.pk, version=1, next_step=CALL)

    case.refresh_from_db()
    assert (case.next_step, case.next_step_at) == (LATER.text, LATER.at)


def test_nobody_plans_a_case_that_nobody_has_taken() -> None:
    case = new_case()

    with pytest.raises(errors.CaseNotTakenError):
        commands.set_next_step(as_(boss()), case_id=case.pk, version=1, next_step=LATER)
    with pytest.raises(errors.CaseNotTakenError):
        commands.note_answer(as_(boss()), case_id=case.pk)
    with pytest.raises(errors.CaseNotTakenError):
        commands.close_case(
            as_(boss()),
            case_id=case.pk,
            version=1,
            outcome=Outcome.LOST,
            reason_id=reason().pk,
        )


def test_only_the_first_answer_counts() -> None:
    owner = seller()
    case = led_by(owner)

    for wrong in (NOW - timedelta(minutes=1), NOW + timedelta(minutes=1)):
        with pytest.raises(errors.InvalidAnswerTimeError):
            commands.note_answer(as_(owner), case_id=case.pk, answered_at=wrong)
    late = case.answer_by + timedelta(minutes=5)
    commands.note_answer(at(late, owner), case_id=case.pk)
    with pytest.raises(errors.CaseAnsweredError):
        commands.note_answer(at(late, owner), case_id=case.pk)

    case.refresh_from_db()
    assert case.answered_at == late


def test_closing_needs_a_reason_for_this_outcome() -> None:
    owner = seller()
    case = led_by(owner)
    unused = OutcomeReason.objects.create(outcome=Outcome.WON, name="stary", is_active=False)

    for wrong in (reason(Outcome.LOST).pk, unused.pk, new_id()):
        with pytest.raises(errors.InvalidOutcomeReasonError):
            commands.close_case(
                as_(owner), case_id=case.pk, version=1, outcome=Outcome.WON, reason_id=wrong
            )
    why = reason(Outcome.WON)
    with pytest.raises(errors.CaseChangedError):
        commands.close_case(
            as_(owner), case_id=case.pk, version=2, outcome=Outcome.WON, reason_id=why.pk
        )
    commands.close_case(
        as_(owner), case_id=case.pk, version=1, outcome=Outcome.WON, reason_id=why.pk, why=" Bo. "
    )

    case.refresh_from_db()
    assert (case.state, case.reason, case.why, case.closed_at) == ("WON", why, "Bo.", NOW)


def test_database_keeps_no_open_case_without_a_plan_and_no_closed_one_without_a_reason() -> None:
    case = led_by(seller())
    wrong: tuple[dict[str, object], ...] = (
        {"next_step": ""},
        {"next_step_at": None},
        {"owner": None},
        {"state": CaseState.LOST},
        {"reason": reason()},
        {"state": CaseState.LOST, "reason": reason()},
        {"state": CaseState.LOST, "closed_at": NOW},
        {"answered_at": NOW - timedelta(minutes=1)},
    )

    for fields in wrong:
        with pytest.raises(IntegrityError), transaction.atomic():
            Case.objects.filter(pk=case.pk).update(**fields)
    done = closed(seller(email="ola@example.test"))
    nobody = {"owner": None, "next_step": "", "next_step_at": None}
    with pytest.raises(IntegrityError), transaction.atomic():
        Case.objects.filter(pk=done.pk).update(**nobody)


def test_closed_case_does_not_change() -> None:
    owner = seller()
    case = closed(owner)

    with pytest.raises(errors.CaseClosedError):
        commands.set_next_step(as_(owner), case_id=case.pk, version=2, next_step=LATER)
    with pytest.raises(errors.CaseClosedError):
        commands.assign_case(as_(boss()), case_id=case.pk, owner_id=boss().pk)
    with pytest.raises(errors.CaseClosedError):
        commands.edit_case(
            as_(owner), case_id=case.pk, version=2, case=CaseData(title="Coś innego")
        )


def test_reopened_case_has_a_plan_again() -> None:
    owner, other = seller(), seller(email="ola@example.test")
    case = closed(owner)

    with pytest.raises(errors.CaseChangedError):
        commands.reopen_case(as_(owner), case_id=case.pk, version=1, next_step=LATER)
    commands.reopen_case(as_(owner), case_id=case.pk, version=2, next_step=LATER, owner_id=other.pk)
    with pytest.raises(errors.CaseOpenError):
        commands.reopen_case(as_(owner), case_id=case.pk, version=3, next_step=LATER)

    case.refresh_from_db()
    assert (case.state, case.reason, case.closed_at) == (CaseState.OPEN, None, None)
    assert (case.owner, case.next_step) == (other, LATER.text)
    # The previous outcome stays in the log.
    before = Event.objects.get(type="case.reopened").payload["before"]
    assert before == {
        "outcome": "LOST",
        "reason_id": str(reason().pk),
        "owner_id": str(owner.pk),
        "stage_id": str(case.stage_id),
    }


def test_case_does_not_come_back_to_somebody_who_has_left() -> None:
    owner = seller()
    case = closed(owner)
    disable_account(owner, actor=boss(), clock=CLOCK)

    with pytest.raises(errors.CaseOwnerWithoutAccessError):
        commands.reopen_case(as_(boss()), case_id=case.pk, version=2, next_step=LATER)
    commands.reopen_case(
        as_(boss()), case_id=case.pk, version=2, next_step=LATER, owner_id=boss().pk
    )


def test_too_long_texts_are_refused_before_the_database() -> None:
    owner = seller()
    case = led_by(owner)

    with pytest.raises(errors.CaseTextTooLongError):
        commands.edit_case(as_(owner), case_id=case.pk, version=1, case=CaseData(title="a" * 201))
    with pytest.raises(errors.CaseTextTooLongError):
        commands.edit_case(
            as_(owner), case_id=case.pk, version=1, case=CaseData(title="a", description="a" * 5001)
        )
    with pytest.raises(errors.CaseTextTooLongError):
        commands.set_next_step(
            as_(owner), case_id=case.pk, version=1, next_step=NextStep("a" * 301, LATER.at)
        )
    with pytest.raises(errors.CaseTextTooLongError):
        commands.close_case(
            as_(owner),
            case_id=case.pk,
            version=1,
            outcome=Outcome.LOST,
            reason_id=reason().pk,
            why="a" * 501,
        )


def test_editing_says_what_has_changed() -> None:
    owner = seller()
    case = led_by(owner)
    wanted = CaseData(title="Kamery i sieć", description="Cztery kamery")

    commands.edit_case(as_(owner), case_id=case.pk, version=1, case=wanted)
    with pytest.raises(errors.CaseChangedError):
        commands.edit_case(as_(owner), case_id=case.pk, version=1, case=ASKED)
    with pytest.raises(errors.CaseUnchangedError):
        commands.edit_case(as_(owner), case_id=case.pk, version=2, case=wanted)

    case.refresh_from_db()
    assert (case.title, case.description) == ("Kamery i sieć", "Cztery kamery")


def test_merged_card_is_still_the_same_customer() -> None:
    owner, old, now = seller(), customer(), customer("Watra (przykład)")
    case = led_by(owner, customer_id=old.pk)
    Case.objects.filter(pk=case.pk).update(confirmed=["HAS_DEPOSIT"])
    merge_customers(as_(boss()), source_id=old.pk, target_id=now.pk)

    commands.edit_case(
        as_(owner), case_id=case.pk, version=1, case=CaseData(title="Nowy", customer_id=now.pk)
    )

    case.refresh_from_db()
    assert (case.title, case.confirmed) == ("Nowy", ["HAS_DEPOSIT"])
    assert Event.objects.get(type="case.changed").payload["data"] == {"fields": ["title"]}


def test_customer_that_the_person_no_longer_sees_stays_on_the_case() -> None:
    owner, known = seller(), customer()
    case = led_by(owner, customer_id=known.pk)
    moved = card(known.name, BusinessLine.SHOPS)
    edit_customer(as_(boss()), customer_id=known.pk, version=1, card=moved)

    without = CaseData(title="Nowy tytuł")
    commands.edit_case(as_(owner), case_id=case.pk, version=1, case=without)
    case.refresh_from_db()
    assert case.customer_id == known.pk

    commands.edit_case(as_(boss()), case_id=case.pk, version=2, case=CaseData(title="Bez klienta"))
    case.refresh_from_db()
    assert case.customer_id is None


def test_customer_who_was_not_named_stays_also_when_the_person_sees_them() -> None:
    owner, known = seller(), customer()
    case = led_by(owner, customer_id=known.pk)
    Case.objects.filter(pk=case.pk).update(confirmed=["HAS_DEPOSIT"])

    commands.edit_case(
        as_(owner),
        case_id=case.pk,
        version=1,
        case=CaseData(title="Nowy tytuł", keeps_customer=True),
    )

    case.refresh_from_db()
    assert (case.customer_id, case.confirmed) == (known.pk, ["HAS_DEPOSIT"])
