"""The bar proposes only what this person may do, and says nothing about the rest (KA 6 of 1.10)."""

import io
import logging
from dataclasses import replace
from typing import Any

import pytest

from apps.customers.models import Customer
from apps.tasks.models import Task
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW, staff
from core.auth.tests.panel import Panel
from core.domain.lines import BusinessLine
from core.modules.tests.builders import turn
from core.permissions.roles import Role
from tests.company import ANNA, MARIA, boss, customer, seller

pytestmark = pytest.mark.django_db
HIDDEN = "Hurtowniazmyslona"


@pytest.fixture
def halny() -> Customer:
    return customer("Hotel Halny", person=ANNA)


def proposed(user: StaffUser, text: str) -> list[dict[str, Any]]:
    answer = Panel(user, "/api/v1").ask("post", "/command/parse", {"text": text})
    assert answer.status_code == 200
    proposals: list[dict[str, Any]] = answer.json()["proposals"]
    return proposals


@pytest.mark.parametrize("text", ["zadzwoń do Hotelu Halnego", "zadzwoń do Anny"])
def test_customer_is_found_in_every_case(halny: Customer, text: str) -> None:
    [proposal] = proposed(seller(), text)

    assert (proposal["kind"], proposal["customer"]["id"]) == ("call", str(halny.pk))
    assert proposal["number"] == "+48600000000"


@pytest.mark.usefixtures("halny")
def test_hidden_customer_and_nobody_give_the_same_answer() -> None:
    stranger = seller(BusinessLine.SHOPS, email="sklep@example.test")

    [hidden] = proposed(stranger, "zadzwoń do Hotelu Halny")
    [nobody] = proposed(seller(email="biznes@example.test"), "zadzwoń do Hotelu Nieznanego")

    assert hidden["kind"] == "draft"
    assert {**hidden, "text": ""} == {**nobody, "text": ""}


@pytest.mark.usefixtures("halny")
@pytest.mark.parametrize("text", ["zadzwoń do Hotelu Halny", "zadanie sprawdzić kopie"])
def test_command_without_the_right_is_only_a_text(text: str) -> None:
    [proposal] = proposed(staff("sklep@example.test", role=Role.SHOP), text)

    assert (proposal["kind"], proposal["text"], proposal["customer"]) == ("draft", text, None)


@pytest.mark.usefixtures("halny")
@pytest.mark.parametrize(
    ("module", "text"), [("customers", "zadzwoń do Hotelu Halny"), ("tasks", "zadanie sprawdzić")]
)
def test_module_turned_off_has_no_commands(module: str, text: str) -> None:
    turn(module, on=False)

    assert proposed(seller(), text)[0]["kind"] == "draft"


def test_who_counts_time_does_not_even_ask() -> None:
    panel = Panel(staff("teren@example.test", role=Role.TIME_ONLY), "/api/v1")

    assert panel.ask("post", "/command/parse", {"text": "1200 netto"}).status_code == 403


@pytest.mark.usefixtures("halny")
def test_asking_changes_nothing() -> None:
    proposed(boss(), "zadanie sprawdzić kopie jutro o 9")

    assert not Task.objects.exists()


def test_text_stays_out_of_the_logs(monkeypatch: pytest.MonkeyPatch) -> None:
    panel = Panel(seller(), "/api/v1")
    output = io.StringIO()
    handler = logging.getHandlerByName("console")
    assert isinstance(handler, logging.StreamHandler)
    monkeypatch.setattr(handler, "stream", output)
    monkeypatch.setattr(logging.getLogger(), "level", logging.DEBUG)

    panel.ask("post", "/command/parse", {"text": f"zadanie {HIDDEN} jutro"})
    refused = panel.ask("post", "/command/parse", {"text": HIDDEN * 20})

    assert refused.status_code == 400
    assert HIDDEN not in refused.content.decode() + output.getvalue()


def many_called(name: str, owner: StaffUser) -> None:
    Customer.objects.bulk_create(
        Customer(
            name=f"{name} {number:04}",
            lines=[BusinessLine.SHOPS],
            owner=owner,
            created_at=NOW,
        )
        for number in range(301)
    )


def test_customer_far_in_the_alphabet_is_found_among_many() -> None:
    owner = boss()
    many_called("Bistro Marka", owner)
    zorza = customer("Zorza", person=replace(MARIA, last_name="Wiśniewska"))

    [proposal] = proposed(owner, "zadzwoń do Marii Wiśniewskiej")

    assert proposal["customer"]["id"] == str(zorza.pk)
    assert proposal["person"] == "Maria Wiśniewska"


def test_name_that_begins_like_too_many_others_points_at_nobody() -> None:
    owner = boss()
    many_called("Marketing", owner)
    customer("Zorza", person=replace(MARIA, first_name="Marek"))

    assert proposed(owner, "zadzwoń do Marka")[0]["kind"] == "draft"


@pytest.mark.parametrize(
    ("name", "text"), [("Pensjonat Dąb", "zadzwoń do Dębu"), ("Karczma Orzeł", "zadzwoń do Orła")]
)
def test_database_finds_a_name_whose_beginning_changes(name: str, text: str) -> None:
    wanted = customer(name, person=ANNA)

    [proposal] = proposed(boss(), text)

    assert proposal["customer"]["id"] == str(wanted.pk)


def test_day_without_a_calendar_of_holidays_is_not_an_error() -> None:
    [proposal] = proposed(boss(), "przypomnij serwis 5.05.9998")

    assert proposal["warning"] == "unsure"
