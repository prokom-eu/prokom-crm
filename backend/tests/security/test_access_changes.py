"""Attempts to get around the rules that protect accounts and access (docs/05 §2)."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from threading import Barrier

import pytest
from django.db import connection

from core.auth.application.accounts import LastOwnerError, disable_account, reset_second_factor
from core.auth.application.locking import AccountChangedError
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK, staff
from core.events.models import Event
from core.permissions.application.access import AccessDeniedError
from core.permissions.application.switches import change_access
from core.permissions.models import AccessSwitch
from core.permissions.roles import Role
from core.permissions.switches import Switch, SwitchKind

EXPORT = Switch(SwitchKind.EXPORT)
ROUNDS = 5


def owners(count: int) -> list[StaffUser]:
    return [staff(f"szef{number}@example.test", role=Role.OWNER) for number in range(count)]


def at_the_same_moment(*actions: Callable[[], None]) -> list[Exception | None]:
    """Runs every action on its own database connection and returns what it raised."""
    start = Barrier(len(actions), timeout=3)

    def run(action: Callable[[], None]) -> Exception | None:
        try:
            connection.ensure_connection()
            start.wait()
            action()
        except Exception as error:  # noqa: BLE001 why: the test looks at every error
            return error
        else:
            return None
        finally:
            connection.close()

    with ThreadPoolExecutor(len(actions)) as pool:
        return list(pool.map(run, actions))


@pytest.mark.django_db
@pytest.mark.parametrize(
    "change",
    [
        lambda user, actor: disable_account(user, actor=actor, clock=CLOCK),
        lambda user, actor: reset_second_factor(user, actor=actor, clock=CLOCK),
        lambda user, actor: change_access(user, EXPORT, enabled=True, actor=actor, clock=CLOCK),
    ],
    ids=["disable_account", "reset_second_factor", "change_access"],
)
def test_right_taken_away_during_the_request_no_longer_works(
    change: Callable[[StaffUser, StaffUser], None],
) -> None:
    """The request has read its account before somebody disabled it."""
    first, second, third = owners(3)
    disable_account(second, actor=first, clock=CLOCK)
    assert second.is_active, "the request still holds the old state"

    with pytest.raises(AccessDeniedError):
        change(third, second)

    assert not Event.objects.filter(actor_id=second.pk).exists()


@pytest.mark.django_db
def test_disabled_person_cannot_reset_their_own_second_factor() -> None:
    owner = owners(1)[0]
    user = staff()
    disable_account(user, actor=owner, clock=CLOCK)

    with pytest.raises(AccessDeniedError):
        reset_second_factor(user, actor=user, clock=CLOCK)


@pytest.mark.django_db(transaction=True)
def test_two_owners_disabling_each_other_leave_one() -> None:
    for number in range(ROUNDS):
        StaffUser.objects.update(is_active=False)
        first = staff(f"a{number}@example.test", role=Role.OWNER)
        second = staff(f"b{number}@example.test", role=Role.OWNER)

        errors = at_the_same_moment(
            partial(disable_account, second, actor=first, clock=CLOCK),
            partial(disable_account, first, actor=second, clock=CLOCK),
        )

        assert StaffUser.objects.filter(is_active=True).count() == 1
        refused = [error for error in errors if error]
        assert len(refused) == 1
        assert isinstance(refused[0], AccessDeniedError)


@pytest.mark.django_db(transaction=True)
def test_changes_made_by_two_people_to_each_other_do_not_lock_forever() -> None:
    """A reset ends the session of the other person, so they may be refused, never left waiting."""
    people = owners(2)

    for _ in range(ROUNDS):
        first, second = (StaffUser.objects.get(pk=person.pk) for person in people)
        errors = at_the_same_moment(
            partial(reset_second_factor, second, actor=first, clock=CLOCK),
            partial(reset_second_factor, first, actor=second, clock=CLOCK),
            partial(change_access, first, EXPORT, enabled=True, actor=second, clock=CLOCK),
            partial(change_access, second, EXPORT, enabled=True, actor=first, clock=CLOCK),
        )
        assert all(error is None or isinstance(error, AccountChangedError) for error in errors)


@pytest.mark.django_db(transaction=True)
def test_the_same_change_sent_twice_at_once_leaves_one_trace() -> None:
    owner, user = owners(2)

    errors = at_the_same_moment(
        *[lambda: change_access(user, EXPORT, enabled=True, actor=owner, clock=CLOCK)] * 6
    )

    assert errors == [None] * 6
    assert AccessSwitch.objects.count() == 1
    assert Event.objects.count() == 1


@pytest.mark.django_db
def test_last_owner_cannot_be_disabled_even_by_themselves() -> None:
    owner = owners(1)[0]

    with pytest.raises(LastOwnerError):
        disable_account(owner, actor=owner, clock=CLOCK)
