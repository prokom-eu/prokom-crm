"""Whom and with what we help today, put together from cases, tasks and drafts (step 1.9)."""

from datetime import datetime, timedelta
from uuid import uuid4

import pytest

from apps.capture.application import day as drafts_of_day
from apps.capture.application.dto import DraftData
from apps.cases.application import day as cases_of_day
from apps.cases.application.commands import note_answer, take_case
from apps.customers.application.commands import add_person
from apps.tasks.application.commands import add_task, finish_task, give_promise, keep_promise
from apps.tasks.application.dto import PromiseData, TaskData, about_case
from apps.today.application.dto import Day, ItemKind
from apps.today.application.queries import (
    day_of,
    day_of_company,
    my_day,
    people_of_the_day,
)
from apps.today.domain.urgency import Situation
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW
from core.calendar.business_calendar import COMPANY_ZONE
from core.domain.lines import BusinessLine
from core.modules.tests.builders import turn
from core.permissions.application.access import AccessDeniedError
from core.permissions.application.records import RecordDeniedError
from core.permissions.roles import Role
from tests.company import ANNA, MARIA, as_, boss, customer, seller
from tests.work import closed, draft_of, led_by, new_case, new_fault, promise_of, task_for

pytestmark = pytest.mark.django_db
HOUR = timedelta(hours=1)
# Everything from the builders is due on this day.
NEXT_DAY = NOW + timedelta(days=1)
WAITS = DraftData(text="Pan od kamer dzwoni trzeci raz", phone="600 000 000", waits_today=True)
OLA = "ola@example.test"


def titles(day: Day) -> list[str]:
    return [one.thing.title for one in day.items]


def test_most_urgent_goes_first_whatever_app_it_comes_from() -> None:
    anna = seller()
    led_by(anna, title="Zapytanie")  # The answer is promised in an hour: 0.5 now.
    task_for(anna, title="Zamów kable")  # Tomorrow: 0.4.
    draft_of(anna, WAITS)  # 0.7.

    day = my_day(anna, now=NOW)

    assert titles(day) == [WAITS.text, "Zapytanie", "Zamów kable"]
    assert [one.situation for one in day.items] == [
        Situation.DRAFT,
        Situation.ANSWER,
        Situation.TOMORROW,
    ]


def test_new_fault_is_before_an_inquiry() -> None:
    led_by(boss(), title="Zapytanie")
    new_fault(title="Kasa nie drukuje")

    day = my_day(boss(), now=NOW)

    assert titles(day) == ["Kasa nie drukuje", "Zapytanie"]
    assert day.items[0].situation is Situation.FAULT


def test_taking_a_case_does_not_make_it_more_urgent() -> None:
    """Whoever takes it gets the promised answer as the first step, which is the same term."""
    anna = seller()
    taken, free = new_case(title="Wzięta"), new_case(title="Do wzięcia")
    take_case(as_(anna), case_id=taken.pk)
    minute = timedelta(minutes=1)

    [first, second] = my_day(anna, now=NOW + minute).items

    assert {first.thing.id, second.thing.id} == {taken.pk, free.pk}
    assert (first.situation, second.situation) == (Situation.ANSWER, Situation.ANSWER)


def test_list_that_is_too_long_loses_the_least_urgent(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cases_of_day, "MOST", 1)
    anna = seller()
    # Answered long ago; only its next step is waiting, until tomorrow.
    answered = led_by(anna, title="Po odpowiedzi")
    note_answer(as_(anna), case_id=answered.pk)
    cases = type(answered).objects
    cases.update(answer_by=NOW - timedelta(days=30), reported_at=NOW - timedelta(days=31))
    late = new_case(title="Bez odpowiedzi")
    cases.filter(pk=late.pk).update(answer_by=NOW - HOUR)

    day = my_day(anna, now=NOW)

    assert (titles(day), day.reaction.answers, day.has_more) == (["Bez odpowiedzi"], 1, True)


def test_drafts_that_did_not_fit_are_mentioned(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(drafts_of_day, "MOST", 1)
    anna = seller()
    draft_of(anna, WAITS)
    assert not my_day(anna, now=NOW).has_more

    draft_of(anna, WAITS)

    day = my_day(anna, now=NOW)
    assert (len(day.items), day.has_more) == (1, True)


def test_friday_shows_the_whole_monday_and_nothing_later() -> None:
    anna = seller()
    monday = datetime(2027, 1, 18, 23, 0, tzinfo=COMPANY_ZONE)
    for title, at in {"Poniedziałek": monday, "Wtorek": monday + HOUR}.items():
        add_task(as_(anna), task=TaskData(title=title, assignee_id=anna.pk, due_at=at), about=None)

    assert titles(my_day(anna, now=NOW + timedelta(days=1))) == ["Poniedziałek"]


def test_done_today_counts_from_the_midnight_of_the_company() -> None:
    """Half past midnight in Poland is still yesterday in UTC."""
    anna = seller()
    task = task_for(anna)
    finish_task(as_(anna), task_id=task.pk)
    tasks = type(task).objects
    tasks.update(done_at=datetime(2027, 1, 14, 0, 30, tzinfo=COMPANY_ZONE))
    assert len(my_day(anna, now=NOW).done) == 1

    tasks.update(done_at=datetime(2027, 1, 13, 23, 30, tzinfo=COMPANY_ZONE))

    assert my_day(anna, now=NOW).done == ()


def test_strip_counts_customers_who_wait_too_long() -> None:
    anna = seller()
    case = led_by(anna, title="Bez odpowiedzi")
    promise_of(anna, case.pk)
    task_for(anna, title="Moje zadanie")
    draft_of(anna, WAITS)
    draft_of(anna)  # Nobody said that this customer waits today.

    early, late = my_day(anna, now=NOW), my_day(anna, now=NEXT_DAY + HOUR)

    assert (early.reaction.answers, early.reaction.promises, early.reaction.drafts) == (0, 0, 1)
    assert (late.reaction.answers, late.reaction.promises, late.reaction.drafts) == (1, 1, 1)
    # A late task is urgent, but no customer waits for it.
    assert {one.thing.kind for one in late.items if one.needs_reaction} == {
        ItemKind.CASE,
        ItemKind.PROMISE,
        ItemKind.DRAFT,
    }


def test_late_step_of_an_answered_case_is_urgent_but_not_in_the_strip() -> None:
    anna = seller()
    note_answer(as_(anna), case_id=led_by(anna).pk)

    [item] = my_day(anna, now=NEXT_DAY + HOUR).items

    assert (item.situation, item.needs_reaction) == (Situation.LATE, False)
    assert item.thing.step


def test_everybody_sees_their_own_and_what_nobody_has_taken() -> None:
    anna, ola = seller(), seller(email=OLA)
    led_by(anna, title="Sprawa Anny")
    led_by(ola, title="Sprawa Oli")
    new_case(title="Do wzięcia")
    new_case(BusinessLine.SHOPS, title="Inna linia")
    task_for(ola, title="Zadanie Oli")

    day = my_day(anna, now=NOW)

    assert set(titles(day)) == {"Sprawa Anny", "Do wzięcia"}
    assert {one.thing.title: one.thing.person_id for one in day.items} == {
        "Sprawa Anny": anna.pk,
        "Do wzięcia": None,
    }


def test_owner_of_the_system_looks_at_a_person_and_at_the_company() -> None:
    anna, ola = seller(), seller(email=OLA)
    led_by(anna, title="Sprawa Anny")
    led_by(ola, title="Sprawa Oli")
    new_case(title="Do wzięcia")

    assert titles(day_of(boss(), anna.pk, now=NOW)) == ["Sprawa Anny"]
    assert set(titles(day_of_company(boss(), now=NOW))) == {
        "Sprawa Anny",
        "Sprawa Oli",
        "Do wzięcia",
    }
    assert {one.id for one in people_of_the_day(boss())} == {anna.pk, ola.pk, boss().pk}


def test_only_the_owner_of_the_system_looks_at_others() -> None:
    anna = seller()

    for ask in (
        lambda: day_of(anna, boss().pk, now=NOW),
        lambda: day_of(anna, anna.pk, now=NOW),
        lambda: day_of_company(anna, now=NOW),
        lambda: people_of_the_day(anna),
    ):
        with pytest.raises(AccessDeniedError):
            ask()


def test_without_the_right_there_is_no_day() -> None:
    with pytest.raises(AccessDeniedError):
        my_day(seller(role=Role.SHOP), now=NOW)


def test_what_is_later_than_the_next_business_day_waits_for_its_day() -> None:
    anna = seller()
    task_for(anna, title="Jutro")

    before = my_day(anna, now=NOW - timedelta(days=2))
    assert titles(before) == []
    assert titles(my_day(anna, now=NOW)) == ["Jutro"]


def test_what_is_done_leaves_the_queue_and_is_remembered_today() -> None:
    anna = seller()
    task = task_for(anna, title="Zrobione")
    case = led_by(anna, title="Sprawa")
    promise = promise_of(anna, case.pk)
    closed(anna)
    finish_task(as_(anna), task_id=task.pk)
    keep_promise(as_(anna), promise_id=promise.pk)

    today, tomorrow = my_day(anna, now=NOW), my_day(anna, now=NEXT_DAY)

    assert titles(today) == ["Sprawa"]
    assert {one.kind for one in today.done} == {ItemKind.CASE, ItemKind.TASK, ItemKind.PROMISE}
    assert tomorrow.done == ()


def test_phone_is_of_the_main_person_and_of_the_draft() -> None:
    anna, hotel = seller(), customer(person=ANNA)
    add_person(as_(boss()), customer_id=hotel.pk, person=MARIA)
    led_by(anna, customer_id=hotel.pk)
    draft_of(anna, WAITS)

    phones = {one.thing.kind: one.thing.phone for one in my_day(anna, now=NOW).items}

    assert phones == {ItemKind.CASE: "+48600000000", ItemKind.DRAFT: "600 000 000"}


def test_promise_has_the_phone_of_whoever_got_it() -> None:
    anna, hotel = seller(), customer(person=ANNA)
    maria = add_person(as_(boss()), customer_id=hotel.pk, person=MARIA)
    case = led_by(anna, customer_id=hotel.pk)
    give_promise(
        as_(anna),
        promise=PromiseData(
            text="Oddzwonię", promised_by=anna.pk, due_at=NEXT_DAY, contact_id=maria
        ),
        about=about_case(case.pk),
    )

    phones = {one.thing.kind: one.thing.phone for one in my_day(anna, now=NOW).items}

    assert phones == {ItemKind.CASE: "+48600000000", ItemKind.PROMISE: "+48600000002"}


def test_nobody_has_a_quiet_day_by_mistake() -> None:
    """An empty day would say "everything is done" about a person who is not there."""
    anna = seller()
    StaffUser.objects.filter(pk=anna.pk).update(is_active=False)

    for person in (anna.pk, uuid4()):
        with pytest.raises(RecordDeniedError):
            day_of(boss(), person, now=NOW)


def test_cases_of_somebody_who_left_are_on_the_list_of_the_owner() -> None:
    anna, ola = seller(), seller(email=OLA)
    led_by(anna, title="Porzucona")
    led_by(ola, title="Prowadzona")
    new_case(title="Do wzięcia")
    StaffUser.objects.filter(pk=anna.pk).update(is_active=False)

    day = day_of_company(boss(), now=NOW)

    assert [one.case.title for one in day.left_alone] == ["Porzucona"]
    assert my_day(boss(), now=NOW).left_alone == ()


def test_module_that_is_off_adds_nothing() -> None:
    anna = seller()
    led_by(anna, title="Sprawa")
    task_for(anna, title="Zadanie")
    draft_of(anna, WAITS)

    for module, left in {"tasks": 2, "capture": 1, "cases": 0}.items():
        turn(module, on=False, user=anna)
        assert len(my_day(anna, now=NOW).items) == left
