"""Two clicks at the same moment, each on its own database connection."""

from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from threading import Event as Signal

import pytest
from django.db import connection, connections

from core.actions.application.command import command
from core.actions.application.context import Context
from core.actions.registry import ActionRegistry
from core.actions.tests.example import ADDED, RIGHT, CodeDTO, codes, context, note, write_code
from core.auth.tests.builders import staff
from core.events.models import Event

pytestmark = pytest.mark.django_db(transaction=True)
SECONDS = 3


class SlowAction:
    """The first call stops halfway until the test lets it go, and then ends as the test wants."""

    def __init__(self, *, first_fails: bool) -> None:
        self.halfway, self.go_on = Signal(), Signal()
        self.first_fails = first_fails
        self.second_backend = 0
        self.call = command(
            name="example.slow",
            description="Powolna",
            permission=RIGHT,
            emits=ADDED.name,
            idempotent=True,
            catalogue=ActionRegistry(),
        )(self._work)

    def _work(self, ctx: Context) -> CodeDTO:
        code = write_code(ctx, "a")
        note(ctx, code)
        if not self.halfway.is_set():
            self.halfway.set()
            assert self.go_on.wait(SECONDS)
            if self.first_fails:
                raise LookupError
        return code


def two_clicks(slow: SlowAction) -> list[Future[CodeDTO]]:
    user = staff()

    def click(before: Callable[[], None]) -> CodeDTO:
        try:
            before()
            return slow.call(context(user))
        finally:
            connections.close_all()

    def remember_backend() -> None:
        connection.ensure_connection()
        slow.second_backend = connection.connection.info.backend_pid

    with ThreadPoolExecutor(2) as pool:
        first = pool.submit(click, lambda: None)
        assert slow.halfway.wait(SECONDS)
        second = pool.submit(click, remember_backend)
        wait_until_blocked(slow)
        slow.go_on.set()
    return [first, second]


def wait_until_blocked(slow: SlowAction) -> None:
    pause = Signal()
    for _ in range(SECONDS * 100):
        with connection.cursor() as cursor:
            cursor.execute("SELECT cardinality(pg_blocking_pids(%s))", [slow.second_backend])
            if cursor.fetchone() != (0,):
                return
        pause.wait(0.01)
    slow.go_on.set()
    pytest.fail("the second call did not wait for the first one")


def test_two_calls_at_once_act_once_and_give_the_same_result() -> None:
    first, second = two_clicks(SlowAction(first_fails=False))

    assert first.result() == second.result()
    assert (codes(), Event.objects.count()) == (["a"], 1)


def test_waiting_call_does_the_work_when_the_first_one_fails() -> None:
    first, second = two_clicks(SlowAction(first_fails=True))

    assert isinstance(first.exception(), LookupError)
    assert second.result().name == "a"
    assert (codes(), Event.objects.count()) == (["a"], 1)
