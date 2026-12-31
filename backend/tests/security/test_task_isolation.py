"""Tasks, promises and comments of another line do not exist for this person (docs/21 §2)."""

import inspect
from collections.abc import Callable
from uuid import UUID

import pytest

from apps.cases.application.work import named_cases
from apps.cases.models import Case
from apps.cases.tests.builders import led_by
from apps.customers.models import Customer
from apps.customers.tests.builders import SHOPS, as_, boss, customer, merged, seller
from apps.tasks.application import commands, queries
from apps.tasks.application.dto import CUSTOMER, PromiseData, TaskData, about_case
from apps.tasks.domain.kinds import Origin
from apps.tasks.models import Comment, Promise, Task
from apps.tasks.tests.builders import TOMORROW, comment_by, promise_of, task_for
from core.actions.application.context import Context, HumanOnlyError
from core.actions.registry import registry
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK, NOW
from core.domain.ids import ObjectRef, new_id
from core.events.domain.actor import Actor
from core.events.models import Event
from core.permissions.application.access import AccessDeniedError
from core.permissions.application.records import RecordDeniedError, visible
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


def _task(who: UUID) -> TaskData:
    return TaskData(title="Zadzwoń", assignee_id=who, due_at=TOMORROW)


# Each on a case, or on what belongs to it.
ACTIONS: dict[str, Callable[[Context, UUID], object]] = {
    "comments.add": lambda ctx, case: commands.add_comment(ctx, case_id=case, text="Dzień dobry"),
    "promises.give": lambda ctx, case: commands.give_promise(
        ctx,
        promise=PromiseData(text="Oddzwonię", promised_by=boss().pk, due_at=TOMORROW),
        about=about_case(case),
    ),
    "promises.keep": lambda ctx, case: commands.keep_promise(ctx, promise_id=_only(Promise, case)),
    "tasks.add": lambda ctx, case: commands.add_task(
        ctx, task=_task(boss().pk), about=about_case(case)
    ),
    "tasks.change": lambda ctx, case: commands.change_task(
        ctx, task_id=_only(Task, case), version=1, task=_task(ctx.require_person().pk)
    ),
    "tasks.finish": lambda ctx, case: commands.finish_task(ctx, task_id=_only(Task, case)),
    "tasks.withdraw": lambda ctx, case: commands.withdraw_task(ctx, task_id=_only(Task, case)),
}
QUERIES: dict[str, Callable[[StaffUser, UUID], object]] = {
    "case_comments": queries.case_comments,
    "case_work": queries.case_work,
    "my_work": lambda user, _case: queries.my_work(user, now=TOMORROW),
}


def _only(model: type[Task | Promise], case: UUID) -> UUID:
    found = model.objects.filter(case_id=case).first()
    return found.pk if found else new_id()


def busy_case() -> UUID:
    case = led_by(boss()).pk
    task_for(boss(), case)
    promise_of(boss(), case)
    comment_by(boss(), case)
    return case


def test_every_action_is_in_the_table() -> None:
    names = {action.info.name for action in registry}

    prefixes = ("tasks.", "promises.", "comments.")
    assert {name for name in names if name.startswith(prefixes)} == ACTIONS.keys()


def test_every_query_is_in_the_table() -> None:
    names = {
        name
        for name, one in vars(queries).items()
        if inspect.isfunction(one) and one.__module__ == queries.__name__ and name[0] != "_"
    }

    assert names == QUERIES.keys()


@pytest.mark.parametrize("name", ACTIONS)
def test_person_of_another_line_changes_nothing(name: str) -> None:
    case, outsider = busy_case(), seller(SHOPS, email="sklep@example.test")
    events = Event.objects.count()

    for one in (case, new_id()):
        with pytest.raises(RecordDeniedError):
            ACTIONS[name](as_(outsider), one)

    assert Event.objects.count() == events


@pytest.mark.parametrize("name", QUERIES)
def test_queries_ask_for_the_right(name: str) -> None:
    with pytest.raises(AccessDeniedError):
        QUERIES[name](seller(email="lada@example.test", role=Role.SHOP), busy_case())


@pytest.mark.parametrize("name", ["case_comments", "case_work"])
def test_card_of_a_case_of_another_line_stays_closed(name: str) -> None:
    outsider = seller(SHOPS, email="sklep@example.test")

    for case in (busy_case(), new_id()):
        with pytest.raises(RecordDeniedError):
            QUERIES[name](outsider, case)


def test_line_taken_away_empties_the_list_of_the_person() -> None:
    """The tasks are still theirs, so only the rule of records hides them."""
    anna, hotel = seller(), ObjectRef(CUSTOMER, customer().pk)
    case = led_by(anna).pk
    task_for(anna, case)
    promise_of(anna, case)
    word = PromiseData(text="Oddzwonię", promised_by=anna.pk, due_at=TOMORROW)
    commands.add_task(as_(anna), task=_task(anna.pk), about=hotel)
    commands.give_promise(as_(anna), promise=word, about=hotel)
    before = queries.my_work(anna, now=TOMORROW)
    assert (len(before.tasks), len(before.broken_promises)) == (2, 2)

    anna.access_switches.all().delete()

    after = queries.my_work(anna, now=TOMORROW)
    assert (after.tasks, after.broken_promises) == ((), ())


def test_customer_moved_to_another_line_has_no_name_at_a_task() -> None:
    anna, moved = seller(), customer("Sklep Zmyślony")
    case = led_by(boss(), customer_id=moved.pk).pk
    task_for(boss(), case)
    promise_of(boss(), case)
    Customer.objects.filter(pk=moved.pk).update(lines=[SHOPS])

    work = queries.case_work(anna, case)

    [task], [promise] = work.tasks, work.promises
    assert (task.customer, promise.customer) == (None, None)
    assert (task.has_hidden_customer, promise.has_hidden_customer) == (True, True)
    seen_by_boss = queries.case_work(boss(), case)
    assert not any(row.has_hidden_customer for row in seen_by_boss.tasks)


def test_names_of_cases_are_only_for_those_who_see_them() -> None:
    case = busy_case()
    outsider = seller(SHOPS, email="sklep@example.test")
    without_right = seller(email="lada@example.test", role=Role.SHOP)

    assert named_cases(outsider, [case]) == named_cases(without_right, [case]) == {}
    assert named_cases(boss(), [case]).keys() == {case}


def test_private_task_is_seen_by_the_two_it_concerns() -> None:
    anna, ola, ewa = (seller(email=f"{name}@example.test") for name in ("anna", "ola", "ewa"))
    commands.add_task(as_(anna), task=_task(ola.pk))

    seen = [visible(one, Task.objects.all()).count() for one in (anna, ola, ewa, boss())]

    assert seen == [1, 1, 0, 1]


def test_line_taken_away_takes_the_records_with_it() -> None:
    anna = seller()
    case = led_by(anna).pk
    task_for(anna, case)
    promise_of(anna, case)
    comment_by(anna, case)
    hotel = ObjectRef(CUSTOMER, customer().pk)
    word = PromiseData(text="Oddzwonię", promised_by=anna.pk, due_at=TOMORROW)
    commands.add_task(as_(anna), task=_task(anna.pk), about=hotel)
    commands.give_promise(as_(anna), promise=word, about=hotel)
    assert visible(anna, Task.objects.all()).count() == 2
    anna.access_switches.all().delete()

    for model in (Task, Promise, Comment):
        assert not visible(anna, model.objects.all()).exists()


def test_customer_of_another_line_gets_no_tasks_from_outside() -> None:
    hotel, outsider = customer(), seller(SHOPS, email="sklep@example.test")
    word = PromiseData(text="Oddzwonię", promised_by=outsider.pk, due_at=TOMORROW)

    for one in (hotel.pk, new_id()):
        about = ObjectRef(CUSTOMER, one)
        with pytest.raises(RecordDeniedError):
            commands.add_task(as_(outsider), task=_task(outsider.pk), about=about)
        with pytest.raises(RecordDeniedError):
            commands.give_promise(as_(outsider), promise=word, about=about)


def test_task_about_a_merged_card_stays_visible() -> None:
    anna, merge = seller(), merged()
    Task.objects.create(
        title="Zadzwoń",
        assignee=anna,
        due_at=TOMORROW,
        origin=Origin.PERSON,
        created_at=NOW,
        customer_id=merge.source_id,
    )

    assert visible(anna, Task.objects.all()).count() == 1


def test_who_sees_a_case_sees_what_belongs_to_it_and_nobody_else() -> None:
    case = busy_case()
    people = [
        boss(),
        seller(),
        seller(SHOPS, email="sklep@example.test"),
        seller(email="czas@example.test", role=Role.TIME_ONLY),
    ]

    for person in people:
        sees_case = visible(person, Case.objects.filter(pk=case)).exists()
        for model in (Task, Promise, Comment):
            assert visible(person, model.objects.filter(case_id=case)).exists() is sees_case


def test_agent_adds_a_task_under_its_own_name_and_gives_no_word() -> None:
    anna = seller()
    case = led_by(anna).pk
    agent = Context(
        actor=Actor.agent(new_id(), on_behalf_of=anna.pk),
        clock=CLOCK,
        user=anna,
        idempotency_key="a",
    )

    added = commands.add_task(agent, task=_task(anna.pk), about=about_case(case))
    for name in ("promises.give", "promises.keep", "comments.add", "tasks.change", "tasks.finish"):
        with pytest.raises(HumanOnlyError):
            ACTIONS[name](agent, case)

    assert Task.objects.get(pk=added).origin == Origin.AGENT
