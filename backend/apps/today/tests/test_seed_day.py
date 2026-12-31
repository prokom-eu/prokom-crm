"""The practice day (`make seed`, step 1.10 KA 3)."""

from collections.abc import Generator
from datetime import timedelta

import pytest
from django.db import transaction
from pytest_django.plugin import DjangoDbBlocker

from apps.capture.application.queries import drafts_to_finish, forgotten_drafts
from apps.cases.application.dto import CaseFilters, CaseRow
from apps.cases.application.kinds import CaseState
from apps.cases.application.queries import case_list
from apps.customers.application.dto import CustomerFilters
from apps.customers.application.queries import customer_list, duplicates_to_decide
from apps.tasks.application.queries import my_work
from apps.today.application.dto import Day, ItemKind
from apps.today.application.queries import my_day
from apps.today.domain.urgency import Situation
from apps.today.tests.practice import WORKING_DAY, practising, seed
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.events.models import Event
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


@pytest.fixture(scope="module")
def seeded(django_db_setup: None, django_db_blocker: DjangoDbBlocker) -> Generator[None]:  # noqa: ARG001 why: pytest passes fixtures by name
    """One seed for all tests that only look at it: it takes a few seconds."""
    with django_db_blocker.unblock(), transaction.atomic():
        seed()
        yield
        transaction.set_rollback(True)


def all_cases(user: StaffUser) -> list[CaseRow]:
    return [case for state in CaseState for case in case_list(user, CaseFilters(state=state)).rows]


def kinds(day: Day, situation: Situation) -> set[ItemKind]:
    return {one.thing.kind for one in day.items if one.situation is situation}


@pytest.mark.usefixtures("seeded")
def test_seed_gives_enough_customers_cases_and_drafts() -> None:
    owner, seller = practising(Role.OWNER), practising(Role.SALES)
    cases = all_cases(owner)
    waiting = [*drafts_to_finish(owner).drafts, *drafts_to_finish(seller).drafts]
    assert len(customer_list(owner, CustomerFilters()).rows) >= 30
    assert len(cases) >= 40
    assert {one.line for one in cases} == {*BusinessLine}
    assert {one.state for one in cases} == {*CaseState}
    assert len({one.stage_id for one in cases}) >= 20
    assert len(waiting) >= 10


@pytest.mark.usefixtures("seeded")
def test_the_day_of_both_people_looks_like_an_ordinary_one() -> None:
    for role in (Role.OWNER, Role.SALES):
        day = my_day(practising(role), now=WORKING_DAY)
        assert day.reaction.answers
        assert day.reaction.promises
        assert day.reaction.drafts
        assert kinds(day, Situation.LATE) == {ItemKind.CASE, ItemKind.TASK, ItemKind.PROMISE}
        assert {one.situation for one in day.items} >= {*Situation} - {Situation.FAULT}
        assert any(one.thing.person_id is None for one in day.items)
        assert day.done


@pytest.mark.usefixtures("seeded")
def test_every_screen_has_something_to_show() -> None:
    owner, seller = practising(Role.OWNER), practising(Role.SALES)
    assert my_work(seller, now=WORKING_DAY).broken_promises
    for person in (owner, seller):
        assert len(customer_list(person, CustomerFilters(owner_id=person.pk)).rows) >= 5
    assert len(duplicates_to_decide(owner).pairs) == 1
    assert forgotten_drafts(owner, now=WORKING_DAY).drafts
    assert BusinessLine.SOFTWARE not in {one.line for one in all_cases(seller)}


@pytest.mark.usefixtures("seeded")
def test_second_seed_changes_nothing() -> None:
    before = Event.objects.count()

    seed(WORKING_DAY + timedelta(days=3))

    assert Event.objects.count() == before


@pytest.mark.usefixtures("seeded")
def test_log_tells_the_story_in_order() -> None:
    moments = [*Event.objects.order_by("id").values_list("occurred_at", flat=True)]
    assert moments == sorted(moments)
    assert moments[-1] < WORKING_DAY
