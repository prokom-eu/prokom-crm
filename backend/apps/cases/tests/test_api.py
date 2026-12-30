"""Cases as the panel sees them (step 1.4)."""

from collections.abc import Iterator
from datetime import timedelta
from typing import Any

import pytest
import time_machine

from apps.cases.domain.progress import Outcome
from apps.cases.models import Case
from apps.cases.permissions import CASES_VIEW
from apps.cases.tests.api import KAMERY, Panel
from apps.cases.tests.builders import CALL, led_by, new_case, reason, stage, start_data
from apps.customers.application.commands import merge_customers
from core.auth.tests.builders import NOW
from core.domain.lines import BusinessLine
from core.permissions.application.team import people_who
from core.permissions.roles import Role
from tests.company import NIP, as_, boss, customer, seller

pytestmark = pytest.mark.django_db
STEP = {"text": CALL.text, "at": CALL.at.isoformat()}


@pytest.fixture(autouse=True)
def _on_that_day() -> Iterator[None]:
    with time_machine.travel(NOW, tick=False):
        yield


NOTHING = {"description": "", "customer_id": None, "estimated_net": None, "source": "PHONE"}


def problem(answer: Any) -> tuple[int, str]:
    return answer.status_code, answer.json()["code"]


def test_from_a_new_case_to_a_won_one() -> None:
    start_data()
    anna, hotel = seller(), customer(nip=NIP)
    panel = Panel(anna)
    wanted = {
        "title": "Kamery w hotelu",
        "description": "Cztery kamery",
        "customer_id": str(hotel.pk),
        "estimated_net": "4200.50",
        "source": "PHONE",
    }
    added = panel.ask("post", data={**KAMERY, "case": wanted})
    assert added.status_code == 201, added.content
    address = f"/{added.json()['id']}"
    offer = {"version": 2, "stage_id": str(stage("oferta").pk)}
    done = {
        "version": 5,
        "outcome": "WON",
        "reason_id": str(reason(Outcome.WON).pk),
        "why": "Szybko",
    }
    for method, what, data in (
        ("post", "/take", None),
        ("put", "/stage", offer),
        ("post", "/answer", {}),
        ("put", "/next-step", {"version": 4, "next_step": STEP}),
        ("post", "/close", done),
    ):
        answer = panel.ask(method, f"{address}{what}", data)
        assert answer.status_code == 204, (what, answer.content)

    card = panel.read(address).json()

    assert card.pop("row") == {
        "id": added.json()["id"],
        "version": 6,
        "number": "S/2027/00001",
        "title": "Kamery w hotelu",
        "line": "BIZNES",
        "kind": "SALE",
        "stage_id": str(stage("oferta").pk),
        "state": "WON",
        "customer": {"id": str(hotel.pk), "name": hotel.name},
        "owner_id": str(anna.pk),
        "owner_name": anna.full_name,
        "next_step": CALL.text,
        "next_step_at": "2027-01-15T10:00:00+01:00",
        "answer_by": "2027-01-14T11:00:00+01:00",
        "answered_at": "2027-01-14T10:00:00+01:00",
        "estimated_net": "4200.50",
    }
    assert card == {
        "description": "Cztery kamery",
        "source": "PHONE",
        "confirmed": [],
        "has_hidden_customer": False,
        "reported_at": "2027-01-14T10:00:00+01:00",
        "closed_at": "2027-01-14T10:00:00+01:00",
        "reason": "cena",
        "why": "Szybko",
        "may_give": True,
    }


def test_closed_gate_says_what_is_missing() -> None:
    owner = seller()
    case = led_by(owner)

    refused = Panel(owner).ask(
        "put", f"/{case.pk}/stage", {"version": 1, "stage_id": str(stage("oferta").pk)}
    )

    assert problem(refused) == (409, "case_gate_closed")
    assert refused.json()["missing"][0] == {"rule": "HAS_NIP", "message": "Dodaj NIP klienta"}


def test_who_comes_second_reads_who_was_first() -> None:
    owner, second = seller(), seller(email="ola@example.test")
    case = led_by(owner)

    refused = Panel(second).ask("post", f"/{case.pk}/take")

    assert problem(refused) == (409, "case_taken")
    assert refused.json()["owner"] == owner.full_name


def test_closing_without_an_outcome_or_a_reason_is_refused() -> None:
    owner = seller()
    case = led_by(owner)

    refused = Panel(owner).ask("post", f"/{case.pk}/close", {"version": 1})

    assert refused.status_code == 400
    assert refused.json()["errors"].keys() == {"outcome", "reason_id"}


def test_case_with_an_owner_and_without_a_step_is_refused() -> None:
    start_data()
    owner = seller()

    refused = Panel(owner).ask("post", data={**KAMERY, "owner_id": str(owner.pk)})

    assert problem(refused) == (400, "case_next_step_missing")


def test_case_can_be_given_edited_and_reopened() -> None:
    owner, other = seller(), seller(email="ola@example.test")
    case = led_by(owner)
    panel, address = Panel(owner), f"/{case.pk}"
    close = {"version": 3, "outcome": "LOST", "reason_id": str(reason().pk)}

    answers = [
        panel.ask("put", address, {"version": 1, "case": {**NOTHING, "title": "Sieć"}}),
        panel.ask("put", f"{address}/owner", {"owner_id": str(other.pk)}),
        panel.ask("post", f"{address}/close", close),
        panel.ask("post", f"{address}/reopen", {"version": 4, "next_step": STEP}),
    ]

    assert [one.status_code for one in answers] == [204] * 4
    card = panel.read(address).json()
    assert (card["row"]["title"], card["row"]["owner_id"]) == ("Sieć", str(other.pk))
    assert (card["row"]["state"], card["reason"], card["may_give"]) == ("OPEN", "", False)


def test_choices_hold_the_lines_of_the_person() -> None:
    start_data()

    choices = Panel(seller()).read("/choices").json()

    [process] = choices["processes"]
    assert process["name"] == "Biznes: sprzedaż"
    assert [one["name"] for one in process["stages"]][:3] == ["zapytanie", "kwalifikacja", "oferta"]
    assert process["stages"][2]["gates"][0] == {
        "rule": "HAS_NIP",
        "message": "Dodaj NIP klienta",
        "is_confirmed_by_person": False,
    }
    assert process["stages"][4]["gates"][0]["is_confirmed_by_person"] is True
    assert {one["outcome"] for one in choices["reasons"]} == {"WON", "LOST", "CANCELLED"}
    assert len(Panel(boss()).read("/choices").json()["processes"]) == 4


def test_owners_are_people_who_see_cases() -> None:
    anna = seller()
    seller(email="sklep@example.test", role=Role.SHOP)

    owners = Panel(anna).read("/owners").json()["owners"]

    assert owners == [{"id": str(anna.pk), "name": anna.full_name, "lines": ["BIZNES"]}]


def found(panel: Panel, **asked: object) -> list[str]:
    answer = panel.ask("post", "/search", asked)
    assert answer.status_code == 200, answer.content
    return [row["title"] for row in answer.json()["rows"]]


def test_list_filters_and_shows_only_own_lines() -> None:
    anna, hotel = seller(), customer()
    led_by(anna, title="Kamery", customer_id=hotel.pk)
    new_case(title="Sieć 100%")
    new_case(BusinessLine.SHOPS, title="Laptop")
    panel = Panel(anna)

    assert found(panel) == ["Sieć 100%", "Kamery"]
    assert found(panel, only_to_take=True) == ["Sieć 100%"]
    assert found(panel, owner_id=str(anna.pk)) == ["Kamery"]
    assert found(panel, customer_id=str(hotel.pk)) == ["Kamery"]
    assert found(panel, text="kam") == ["Kamery"]
    assert found(panel, text="S/2027/00002") == ["Sieć 100%"]
    assert found(panel, text="%") == ["Sieć 100%"]
    assert found(panel, state="WON") == []
    assert found(panel, line="SKLEPY") == []
    assert found(panel, kind="SALE", line="BIZNES") == ["Sieć 100%", "Kamery"]


def test_customer_of_another_line_is_neither_named_nor_a_filter() -> None:
    owner, hidden = seller(), customer()
    case = led_by(owner, customer_id=hidden.pk)
    type(hidden).objects.filter(pk=hidden.pk).update(lines=["SKLEPY"])
    panel = Panel(owner)

    card = panel.read(f"/{case.pk}").json()

    assert (card["row"]["customer"], card["has_hidden_customer"]) == (None, True)
    refused = panel.ask("post", "/search", {"customer_id": str(hidden.pk)})
    assert problem(refused) == (403, "record_denied")


def test_list_goes_on_from_the_last_case(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apps.cases.application.queries.PAGE", 2)
    for number in range(3):
        new_case(title=f"Sprawa {number}")
    panel = Panel(boss())
    first = panel.ask("post", "/search", {}).json()

    assert first["has_more"] is True
    assert found(panel, after=first["rows"][-1]["id"]) == ["Sprawa 0"]


def test_reading_the_list_takes_the_same_number_of_questions(
    django_assert_num_queries: Any,
) -> None:
    from apps.cases.application.dto import CaseFilters  # noqa: PLC0415 why: only here
    from apps.cases.application.queries import case_list  # noqa: PLC0415 why: as above

    user = seller()
    for number in range(4):
        case = customer(f"Firma {number}")
        led_by(user, customer_id=case.pk)
    assert Case.objects.count() == 4

    with django_assert_num_queries(5):
        case_list(user, CaseFilters())


def test_time_of_the_answer_is_the_time_of_the_company() -> None:
    owner = seller()
    case = led_by(owner)
    later = NOW + timedelta(minutes=20)

    with time_machine.travel(later, tick=False):
        noted = Panel(owner).ask(
            "post", f"/{case.pk}/answer", {"answered_at": "2027-01-14T10:05:00+01:00"}
        )

    assert noted.status_code == 204
    case.refresh_from_db()
    assert case.answered_at == NOW + timedelta(minutes=5)


def test_editing_without_a_field_does_not_clear_it() -> None:
    owner = seller()
    case = led_by(owner, description="Cztery kamery")

    refused = Panel(owner).ask("put", f"/{case.pk}", {"version": 1, "case": {"title": "Sieć"}})

    assert refused.status_code == 400
    case.refresh_from_db()
    assert case.description == "Cztery kamery"


@pytest.mark.parametrize("moment", ["2027-01-15T10:00:00", "2027-01-15", "0001-01-01T00:00:00"])
def test_moment_without_a_zone_is_refused(moment: str) -> None:
    owner = seller()
    case = led_by(owner)
    panel, step = Panel(owner), {"text": "Zadzwoń", "at": moment}

    answers = [
        panel.ask("post", data={**KAMERY, "reported_at": moment}),
        panel.ask("put", f"/{case.pk}/next-step", {"version": 1, "next_step": step}),
        panel.ask("post", f"/{case.pk}/answer", {"answered_at": moment}),
    ]

    assert [one.status_code for one in answers] == [400] * 3


def test_merged_card_comes_back_from_the_screen_as_the_same_customer() -> None:
    owner, old, now = seller(), customer(), customer("Watra (przykład)")
    case = led_by(owner, customer_id=old.pk)
    merge_customers(as_(boss()), source_id=old.pk, target_id=now.pk)
    panel, address = Panel(owner), f"/{case.pk}"
    shown = panel.read(address).json()["row"]["customer"]["id"]

    panel.ask(
        "put", address, {"version": 1, "case": {**NOTHING, "title": "Nowy", "customer_id": shown}}
    )

    case.refresh_from_db()
    assert (shown, case.title, case.customer_id) == (str(now.pk), "Nowy", old.pk)
    assert found(panel, customer_id=str(now.pk)) == ["Nowy"]


@pytest.mark.parametrize(("sent", "stays"), [({}, True), ({"customer_id": None}, False)])
def test_customer_leaves_the_case_only_when_the_screen_says_so(
    sent: dict[str, None], stays: bool
) -> None:
    owner, known = seller(), customer()
    case = led_by(owner, customer_id=known.pk)
    data = {"title": "Nowy", "description": "", "estimated_net": None, "source": "PHONE", **sent}

    answer = Panel(owner).ask("put", f"/{case.pk}", {"version": 1, "case": data})

    case.refresh_from_db()
    assert (answer.status_code, case.title) == (204, "Nowy")
    assert case.customer_id == (known.pk if stays else None)


def test_owners_take_two_questions(django_assert_num_queries: Any) -> None:
    for number in range(3):
        seller(email=f"osoba{number}@example.test")

    with django_assert_num_queries(2):
        people_who(CASES_VIEW)
