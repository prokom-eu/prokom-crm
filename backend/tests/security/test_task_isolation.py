"""Tasks, promises and comments of another line do not exist for this person (docs/21 §2)."""

import inspect
from collections.abc import Callable
from uuid import UUID

import pytest

from apps.cases.tests.builders import led_by
from apps.customers.tests.builders import SHOPS, as_, boss, seller
from apps.tasks.application import commands, queries
from apps.tasks.application.dto import PromiseData, TaskData, about_case
from apps.tasks.models import Comment, Promise, Task
from apps.tasks.tests.builders import TOMORROW, comment_by, promise_of, task_for
from core.actions.application.context import Context
from core.actions.registry import registry
from core.auth.models import StaffUser
from core.domain.ids import new_id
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
}
QUERIES: dict[str, Callable[[StaffUser, UUID], object]] = {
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
def test_queries_ask_for_the_right_and_the_line(name: str) -> None:
    case = busy_case()

    outsider = seller(SHOPS, email="sklep@example.test")
    with pytest.raises(RecordDeniedError):
        queries.case_work(outsider, case)
    assert queries.my_work(outsider, now=TOMORROW).tasks == ()
    with pytest.raises(AccessDeniedError):
        QUERIES[name](seller(email="lada@example.test", role=Role.SHOP), case)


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
    anna.access_switches.all().delete()

    for model in (Task, Promise, Comment):
        assert not visible(anna, model.objects.all()).exists()
