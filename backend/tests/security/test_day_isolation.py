"""The screen of the day joins three apps, so it could show around any of their rules (step 1.9)."""

import inspect
from datetime import timedelta

import pytest
import time_machine

from apps.capture.application.dto import DraftData
from apps.tasks.application.commands import add_task, finish_task
from apps.tasks.application.dto import TaskData
from apps.today.application import queries
from apps.today.application.queries import (
    day_of,
    day_of_company,
    my_day,
    people_of_the_day,
)
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW
from core.auth.tests.panel import Panel
from core.domain.lines import BusinessLine
from core.modules.tests.builders import turn
from core.permissions.application.access import AccessDeniedError
from core.permissions.models import AccessSwitch
from core.permissions.switches import SwitchKind
from tests.company import ANNA, as_, boss, customer, seller
from tests.work import closed, draft_of, led_by, new_case, promise_of, task_for

pytestmark = pytest.mark.django_db
SHOPS = BusinessLine.SHOPS
# Late enough for all of it to be urgent.
LATER = NOW + timedelta(days=1, hours=1)
FOR_THE_OWNER = {
    "day_of": lambda user: day_of(user, user.pk, now=NOW),
    "day_of_company": lambda user: day_of_company(user, now=NOW),
    "people_of_the_day": people_of_the_day,
}


def busy_seller() -> StaffUser:
    """With something of every kind."""
    anna = seller()
    case = led_by(anna, customer_id=customer(person=ANNA).pk)
    task_for(anna, case.pk)
    promise_of(anna, case.pk)
    draft_of(anna, DraftData(text="Dzwonił trzeci raz", waits_today=True))
    new_case(title="Nikt nie wziął")
    return anna


def test_every_question_is_checked_here() -> None:
    asked = {
        name
        for name, one in vars(queries).items()
        if inspect.isfunction(one) and one.__module__ == queries.__name__ and name[0] != "_"
    }

    assert asked == {"my_day", *FOR_THE_OWNER}


def test_somebody_of_another_line_sees_nothing() -> None:
    anna = busy_seller()
    outsider = seller(SHOPS, email="sklep@example.test")

    assert len(my_day(anna, now=LATER).items) == 5
    day = my_day(outsider, now=LATER)
    assert (day.items, day.done, day.left_alone) == ((), (), ())
    assert (day.reaction.answers, day.reaction.promises, day.reaction.drafts) == (0, 0, 0)


@pytest.mark.parametrize("name", FOR_THE_OWNER)
def test_only_the_owner_of_the_system_asks_about_others(name: str) -> None:
    with pytest.raises(AccessDeniedError):
        FOR_THE_OWNER[name](seller())


def test_line_taken_away_takes_the_cases_from_the_day() -> None:
    """The case still has this owner, who may no longer see it."""
    anna = busy_seller()
    AccessSwitch.objects.filter(user=anna, kind=SwitchKind.LINE).update(enabled=False)

    kinds = {one.thing.kind.value for one in my_day(anna, now=LATER).items}

    assert kinds == {"DRAFT"}


def test_module_that_is_off_does_not_leak_through_the_others() -> None:
    anna = seller()
    case = led_by(anna, customer_id=customer(person=ANNA).pk)
    task_for(anna, case.pk)
    promise_of(anna, case.pk)

    turn("customers", on=False, user=anna)
    things = [one.thing for one in my_day(anna, now=NOW).items]
    assert [(one.customer, one.phone, one.has_hidden_customer) for one in things] == [
        (None, "", True)
    ] * 3

    turn("cases", on=False, user=anna)
    things = [one.thing for one in my_day(anna, now=NOW).items]
    assert [(one.kind.value, one.case) for one in things] == [("TASK", None), ("PROMISE", None)]


def test_what_was_done_goes_away_with_the_line() -> None:
    anna = seller()
    closed(anna)
    finish_task(as_(anna), task_id=task_for(anna, led_by(anna).pk).pk)
    assert len(my_day(anna, now=NOW).done) == 2

    AccessSwitch.objects.filter(user=anna, kind=SwitchKind.LINE).update(enabled=False)

    assert my_day(anna, now=NOW).done == ()


FIELDS = {
    "items": {
        *("kind", "id", "title", "step", "situation", "until", "needs_reaction", "person_id"),
        *("person_name", "customer", "has_hidden_customer", "phone", "case", "progress"),
    },
    "done": {"kind", "id", "title", "case_id"},
    "left_alone": {"case", "owner_name"},
}


@pytest.mark.parametrize("whose", ["", "/company", "/people/{pk}"])
def test_day_has_only_the_fields_from_this_list(whose: str) -> None:
    """So an amount cannot come in quietly with a new field."""
    owner, gone = boss(), seller(email="odeszla@example.test")
    led_by(owner)
    closed(owner)
    led_by(gone)
    StaffUser.objects.filter(pk=gone.pk).update(is_active=False)

    with time_machine.travel(NOW, tick=False):
        day = Panel(owner, "/api/v1").read(f"/today{whose.format(pk=owner.pk)}").json()

    assert set(day) == {*FIELDS, "reaction", "has_more"}
    for part, fields in FIELDS.items():
        assert all(set(one) == fields for one in day[part])
    assert day["items"]
    assert day["done"]
    assert bool(day["left_alone"]) == (whose == "/company")


def test_customer_of_another_line_has_neither_a_name_nor_a_phone() -> None:
    """A task about them belongs to a case of our line."""
    anna = seller()
    foreign = customer("Sklep obcy (przykład)", SHOPS, person=ANNA)
    case = led_by(anna)
    type(case).objects.filter(pk=case.pk).update(customer_id=foreign.pk)
    add_task(
        as_(boss()),
        task=TaskData(title="Zadzwoń", assignee_id=anna.pk, due_at=LATER),
        about=None,
    )

    task_for(anna, case.pk)

    things = [one.thing for one in my_day(anna, now=NOW).items]

    assert [(one.customer, one.phone) for one in things] == [(None, "")] * 3
    assert {one.has_hidden_customer for one in things} == {True, False}
