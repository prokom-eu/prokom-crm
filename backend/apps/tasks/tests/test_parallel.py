"""Two people press the button at the same moment."""

import pytest

from apps.tasks.application.commands import finish_task, keep_promise
from apps.tasks.application.errors import PromiseKeptError, TaskDoneError
from apps.tasks.tests.builders import promise_of, task_for
from tests.company import as_, seller
from tests.parallel import at_the_same_moment
from tests.work import led_by

pytestmark = pytest.mark.django_db(transaction=True)


def test_only_one_of_two_people_finishes_a_task_or_keeps_a_word() -> None:
    anna, ola = seller(), seller(email="ola@example.test")
    case = led_by(anna).pk
    task, promise = task_for(anna, case), promise_of(anna, case)

    finished = at_the_same_moment(
        *[lambda who=who: finish_task(as_(who), task_id=task.pk) for who in (anna, ola)]
    )
    kept = at_the_same_moment(
        *[lambda who=who: keep_promise(as_(who), promise_id=promise.pk) for who in (anna, ola)]
    )

    assert sum(isinstance(one, TaskDoneError) for one in finished) == 1
    assert sum(isinstance(one, PromiseKeptError) for one in kept) == 1
