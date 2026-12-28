"""Two owners change one thing at the same moment, each on their own database connection."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.db import connections

from core.actions.application.context import Context
from core.auth.application.session_time import IDLE_MINUTES
from core.auth.tests.builders import CLOCK, staff
from core.events.models import Event
from core.modules.application.commands import switch_module
from core.modules.models import ModuleSwitch
from core.modules.tests.builders import register_examples
from core.permissions.roles import Role
from core.settings.application.commands import change_setting
from core.settings.models import Setting

pytestmark = pytest.mark.django_db(transaction=True)


def at_once(*changes: Callable[[Context], object]) -> None:
    owner = staff(role=Role.OWNER)
    start = Barrier(len(changes))

    def run(number: int) -> None:
        try:
            ctx = Context.for_person(owner, clock=CLOCK, idempotency_key=f"k{number}")
            start.wait(3)
            changes[number](ctx)
        finally:
            connections.close_all()

    with ThreadPoolExecutor(len(changes)) as pool:
        list(pool.map(run, range(len(changes))))


def test_both_changes_of_a_setting_are_in_the_history() -> None:
    values = [20, 30, 40, 50]

    at_once(
        *(
            lambda ctx, value=value: change_setting(ctx, key=IDLE_MINUTES.key, value=value)
            for value in values
        )
    )

    assert sorted(Setting.objects.values_list("value", flat=True)) == values
    assert Setting.objects.filter(valid_to=None).count() == 1


def test_first_switches_of_a_module_do_not_collide(monkeypatch: pytest.MonkeyPatch) -> None:
    register_examples(monkeypatch)

    at_once(*[lambda ctx: switch_module(ctx, module="customers", enabled=False)] * 4)

    assert ModuleSwitch.objects.count() == 1
    assert Event.objects.filter(type="module.switched").count() == 4
