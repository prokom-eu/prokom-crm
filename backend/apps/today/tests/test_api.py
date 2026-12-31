"""The day as the panel gets it (step 1.9)."""

from collections.abc import Iterator
from decimal import Decimal

import pytest
import time_machine
from pytest_django import DjangoAssertNumQueries

from apps.capture.application.dto import DraftData
from core.auth.tests.builders import NOW
from core.auth.tests.panel import Panel
from core.domain.money import Money
from core.modules.registry import modules
from tests.company import ANNA, boss, customer, seller
from tests.work import draft_of, led_by, promise_of, task_for

pytestmark = pytest.mark.django_db
# Constant, whatever the number of rows; most of them read names of customers and cases.
QUESTIONS = 37


@pytest.fixture(autouse=True)
def _on_that_day() -> Iterator[None]:
    with time_machine.travel(NOW, tick=False):
        yield


def test_day_says_who_waits_for_what() -> None:
    anna, hotel = seller(), customer(person=ANNA)
    case = led_by(anna, customer_id=hotel.pk)

    day = Panel(anna, "/api/v1").read("/today").json()

    [item] = day["items"]
    assert item == {
        "kind": "CASE",
        "id": str(case.pk),
        "title": case.title,
        "step": case.next_step,
        "situation": "ANSWER",
        "until": item["until"],
        "needs_reaction": False,
        "person_id": str(anna.pk),
        "person_name": anna.full_name,
        "customer": {"id": str(hotel.pk), "name": hotel.name},
        "has_hidden_customer": False,
        "phone": "+48600000000",
        "case": {"id": str(case.pk), "number": case.number, "title": case.title},
        "progress": {
            "version": case.version,
            "line": case.line,
            "kind": "SALE",
            "stage_id": str(case.stage_id),
            "is_answered": False,
        },
    }
    assert day["reaction"] == {"answers": 0, "promises": 0, "drafts": 0}


def test_day_has_no_amounts() -> None:
    """KA 2: also when the case has an estimate."""
    led_by(boss(), estimated=Money(Decimal("48123.45")))

    answer = Panel(boss(), "/api/v1").read("/today/company")

    assert "48123" not in answer.content.decode()


def test_strip_cannot_be_turned_off() -> None:
    """KA 4: the module that shows it has no switch."""
    assert not modules.get("today").can_be_off


def test_owner_of_the_system_opens_the_day_of_a_person() -> None:
    anna = seller()
    led_by(anna, title="Sprawa Anny")
    panel = Panel(boss(), "/api/v1")

    people = panel.read("/today/people").json()["people"]
    day = panel.read(f"/today/people/{anna.pk}").json()

    assert {"id": str(anna.pk), "name": anna.full_name} in people
    assert [one["title"] for one in day["items"]] == ["Sprawa Anny"]


@pytest.mark.parametrize("count", [1, 4])
def test_number_of_questions_does_not_grow(
    count: int, django_assert_num_queries: DjangoAssertNumQueries
) -> None:
    anna = seller()
    for number in range(count):
        hotel = customer(f"Hotel {number} (przykład)", person=ANNA)
        case = led_by(anna, customer_id=hotel.pk)
        task_for(anna, case.pk)
        promise_of(anna, case.pk)
        draft_of(anna, DraftData(text="Dzwonił", waits_today=True))
    panel = Panel(anna, "/api/v1")

    with django_assert_num_queries(QUESTIONS):
        panel.read("/today")
