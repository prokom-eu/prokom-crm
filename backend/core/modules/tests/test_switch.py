"""KA2 of step 0.5: who has which module (docs/05 §6)."""

import pytest

from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK, NOW, staff
from core.domain.ids import new_id
from core.events.models import Event
from core.modules.application.commands import NoSuchPersonError, switch_module
from core.modules.application.queries import is_on, modules_on
from core.modules.models import ModuleSwitch
from core.modules.registry import UnknownModuleError
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


@pytest.fixture
def owner() -> Context:
    return Context.for_person(staff("szef@example.test", role=Role.OWNER), clock=CLOCK)


def on(user: StaffUser | None) -> set[str]:
    return set(modules_on(user))


def test_without_any_switch_the_author_of_the_module_decides() -> None:
    assert on(staff()) == {"customers", "today"}


def test_company_switch_turns_the_module_off_for_everybody(owner: Context) -> None:
    switch_module(owner, module="customers", enabled=False)

    assert on(staff()) == {"today"}
    assert on(owner.user) == {"today"}
    assert on(None) == {"today"}


def test_one_person_may_try_a_module_before_the_others(owner: Context) -> None:
    anna = staff()

    switch_module(owner, module="trial", enabled=True, person_id=anna.pk)

    assert is_on("trial", anna)
    assert not is_on("trial", staff("piotr@example.test"))
    assert not is_on("trial", None)


def test_switch_of_a_person_wins_until_it_is_removed(owner: Context) -> None:
    anna = staff()
    switch_module(owner, module="customers", enabled=False, person_id=anna.pk)
    switch_module(owner, module="customers", enabled=True)
    assert not is_on("customers", anna)

    switch_module(owner, module="customers", enabled=None, person_id=anna.pk)

    assert is_on("customers", anna)


def test_switch_says_who_changed_it_and_when(owner: Context) -> None:
    for enabled in (False, True):
        switch_module(owner, module="customers", enabled=enabled)

    [switch] = ModuleSwitch.objects.all()
    assert (switch.enabled, switch.changed_by, switch.changed_at) == (True, owner.user, NOW)


def test_every_change_leaves_an_event(owner: Context) -> None:
    anna = staff()

    switch_module(owner, module="customers", enabled=False, person_id=anna.pk)
    switch_module(owner, module="customers", enabled=None, person_id=anna.pk)

    events = Event.objects.order_by("id")
    data = {"module": "customers", "person": str(anna.pk)}
    assert [event.payload for event in events] == [
        {"before": {"enabled": None}, "after": {"enabled": False}, "data": data},
        {"before": {"enabled": False}, "after": {"enabled": None}, "data": data},
    ]
    assert events[0].subject_id == events[1].subject_id


def test_mistyped_module_and_person_are_refused(owner: Context) -> None:
    with pytest.raises(UnknownModuleError):
        switch_module(owner, module="custmers", enabled=False)
    with pytest.raises(NoSuchPersonError):
        switch_module(owner, module="customers", enabled=False, person_id=new_id())

    assert not ModuleSwitch.objects.exists()
