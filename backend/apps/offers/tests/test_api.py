"""Offers as the screen sees them (step 1.14)."""

from collections.abc import Iterator
from typing import Any

import pytest
import time_machine

from apps.offers.models import Offer
from apps.offers.tests.api import Panel, content, line
from apps.offers.tests.builders import card, offer, sent, without_costs, written
from core.auth.tests.builders import NOW
from core.domain.ids import new_id
from core.events.models import Event
from tests.company import boss, customer, seller
from tests.work import give_customer, led_by, why_won

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def frozen_time() -> Iterator[None]:
    with time_machine.travel(NOW, tick=False):
        yield


def test_offer_is_made_written_and_read() -> None:
    anna = seller()
    panel, case = Panel(anna), led_by(anna)
    added = panel.ask("post", data={"case_id": str(case.pk), "kind": "FULL"})
    assert added.status_code == 201
    address = f"/{added.json()['id']}"

    written = content(anna.pk, line(quantity="3.000", discount_percent="10.00"))
    saved = panel.ask("put", address, {"version": 1, "content": written})

    assert saved.status_code == 200
    assert saved.json() == panel.read(address).json()
    row, page = saved.json()["row"], saved.json()["content"]
    assert (row["number"], row["version"], row["state"]) == ("BIZ/2027/01/001", 2, "DRAFT")
    assert (row["net"], row["gross"]) == ("270.00", "332.10")
    assert (page["blocks"], page["terms"]) == (["TERMS", "CONTACT"], "Termin 7 dni")
    shown = page["variants"][0]["lines"][0]
    assert (shown["quantity"], shown["unit_net"], shown["value"]) == ("3", "90.00", "270.00")
    assert page["variants"][0]["by_rate"] == [
        {"vat_rate": "23", "net": "270.00", "vat": "62.10", "gross": "332.10"}
    ]


def test_answer_can_be_sent_back_as_it_came() -> None:
    known, panel = offer(), Panel(boss())
    address = f"/{known.pk}"
    lines = [line(), line(kind="TEXT", quantity=None, unit_price=None, entered_as=None)]
    first = panel.ask("put", address, {"version": 1, "content": content(boss().pk, *lines)}).json()
    shown = first["content"]["variants"][0]["lines"]
    kept = [{name: one[name] for name in ("id", *line())} for one in shown]

    second = panel.ask("put", address, {"version": 2, "content": content(boss().pk, *kept)})

    assert second.status_code == 200
    ids = [one["id"] for one in second.json()["content"]["variants"][0]["lines"]]
    assert ids == [one["id"] for one in kept]


def test_preview_counts_and_saves_nothing() -> None:
    known, panel = offer(), Panel(boss())
    before = card(boss(), known)

    seen = panel.ask("post", f"/{known.pk}/preview", content(boss().pk, line()))

    assert seen.status_code == 200
    variant = seen.json()["variants"][0]
    assert (variant["gross"], variant["id"], variant["lines"][0]["id"]) == ("123.00", None, None)
    assert card(boss(), known) == before


def test_older_screen_gets_409_and_what_is_saved_now() -> None:
    known, panel = offer(), Panel(boss())
    address, body = f"/{known.pk}", {"version": 1, "content": content(boss().pk, line())}
    saved = panel.ask("put", address, body).json()

    late = panel.ask("put", address, body)

    assert (late.status_code, late.json()["code"]) == (409, "offer_changed")
    assert late["Content-Type"] == "application/problem+json"
    assert late.json()["current"] == saved


def test_list_can_be_narrowed_and_read_in_parts() -> None:
    first, second = offer(), offer()
    panel = Panel(boss())

    def found(**asked: Any) -> list[str]:
        answer = panel.ask("post", "/search", asked)
        assert answer.status_code == 200
        return [row["id"] for row in answer.json()["rows"]]

    assert found() == [str(second.pk), str(first.pk)]
    assert found(after=str(second.pk)) == [str(first.pk)]
    assert found(text="/002", state="DRAFT", kind="FULL", line="BIZNES") == [str(second.pk)]
    assert found(case_id=str(first.case_id)) == [str(first.pk)]


def test_one_version_can_be_read_by_its_number() -> None:
    known, panel = offer(), Panel(boss())

    assert panel.read(f"/{known.pk}/versions/1").json()["number"] == 1
    assert panel.read(f"/{known.pk}/versions/2").status_code == 403


@pytest.mark.parametrize(
    ("changed", "code"),
    [
        ({"name": ""}, "offer_line_name_missing"),
        ({"unit_price": None}, "offer_line_price_missing"),
        ({"id": str(new_id())}, "offer_line_unknown"),
        ({"catalog_id": str(new_id())}, "offer_catalog_item_missing"),
        ({"vat_rate": "7"}, "unknown_vat_rate"),
        ({"quantity": "0.000"}, "invalid_quantity"),
        ({"discount_percent": "100.01"}, "invalid_discount"),
        ({"unit_price": "-1.00"}, "invalid_price"),
        ({"unit_price": "9999999999.00", "quantity": "9"}, "invalid_amount"),
        ({"unit_price": 12.5}, "invalid"),
        ({"quantity": None}, "invalid"),
        ({"entered_as": None}, "invalid"),
        ({"profit": "1.00"}, "invalid"),
    ],
)
def test_mistake_in_a_line_is_named(changed: dict[str, Any], code: str) -> None:
    known, panel = offer(), Panel(boss())
    body = {"version": 1, "content": content(boss().pk, line(**changed))}

    answer = panel.ask("put", f"/{known.pk}", body)

    assert (answer.status_code, answer.json()["code"]) == (400, code)
    assert answer.json()["title"] != "Nie można wykonać tej czynności."
    assert Offer.objects.get(pk=known.pk).version == 1


@pytest.mark.parametrize("missing", ["terms", "blocks", "variants", "valid_until"])
def test_field_left_out_is_a_mistake_and_not_an_empty_one(missing: str) -> None:
    known, panel = offer(), Panel(boss())
    written = content(boss().pk, line())
    del written[missing]

    answer = panel.ask("put", f"/{known.pk}", {"version": 1, "content": written})

    assert answer.json()["errors"].keys() == {f"content.{missing}"}


def test_offer_goes_to_the_customer_and_wins_the_case() -> None:
    known, panel = offer(), Panel(boss())
    address = f"/{known.pk}"
    written = {"version": 1, "content": content(boss().pk, line())}
    panel.ask("put", address, written)

    sending = [panel.ask("post", f"{address}/sent", {"version": 2}, key="k1") for _ in range(2)]
    taken = panel.ask("post", f"{address}/accept", {"version": 3, "reason_id": str(why_won())})

    assert [one.status_code for one in (*sending, taken)] == [200, 200, 200]
    assert sending[0].json()["content"]["sent_at"] is not None
    assert Event.objects.filter(type="offer.version.sent").count() == 1
    assert taken.json()["row"]["state"] == "ACCEPTED"
    chosen = taken.json()["content"]["variants"][0]["id"]
    assert taken.json()["accepted_variant_id"] == chosen


def test_sent_version_cannot_be_changed_through_the_api() -> None:
    known, panel = sent(), Panel(boss())
    address = f"/{known.pk}"
    before = panel.read(f"{address}/versions/1").json()
    written = content(boss().pk, line(unit_price="1.00"))

    put = panel.ask("put", address, {"version": 3, "content": written})
    counted = panel.ask("post", f"{address}/preview", written)

    for refusal in (put, counted):
        assert (refusal.status_code, refusal.json()["code"]) == (409, "offer_frozen")
    for method in ("put", "patch", "delete", "post"):
        assert panel.ask(method, f"{address}/versions/1", {}).status_code == 405
    assert panel.read(f"{address}/versions/1").json() == before


def test_refused_offer_gets_a_new_version_and_keeps_the_old_one() -> None:
    known, panel = sent(), Panel(boss())
    address = f"/{known.pk}"

    refused = panel.ask("post", f"{address}/reject", {"version": 3, "why": "Za drogo"})
    again = panel.ask("post", f"{address}/versions", {"version": 4})

    assert (refused.json()["row"]["state"], again.json()["row"]["state"]) == ("REJECTED", "DRAFT")
    assert (again.status_code, again.json()["rejected_because"]) == (200, "Za drogo")
    assert again.json()["content"]["number"] == 2
    assert panel.read(f"{address}/versions/1").json()["number"] == 1


def test_offer_is_copied_to_another_case() -> None:
    known, case = sent(), led_by(boss())

    copy = Panel(boss()).ask("post", f"/{known.pk}/copy", {"case_id": str(case.pk)})

    assert copy.status_code == 201
    assert Offer.objects.get(pk=copy.json()["id"]).case_id == case.pk


@pytest.mark.parametrize(
    ("address", "body"),
    [
        ("sent", {}),
        ("versions", {}),
        ("reject", {}),
        ("accept", {"reason_id": str(new_id())}),
    ],
)
def test_every_older_screen_gets_what_is_saved_now(address: str, body: dict[str, Any]) -> None:
    known, person = sent(), without_costs(seller())
    panel = Panel(person)

    late = panel.ask("post", f"/{known.pk}/{address}", {"version": 2, **body})

    assert (late.status_code, late.json()["code"]) == (409, "offer_changed")
    assert late.json()["current"] == panel.read(f"/{known.pk}").json()
    assert "costs" not in late.content.decode()


def test_accepted_offer_answers_with_a_reason_why_nothing_more_happens() -> None:
    known, panel = sent(), Panel(boss())
    panel.ask("post", f"/{known.pk}/accept", {"version": 3, "reason_id": str(why_won())})

    late = panel.ask("post", f"/{known.pk}/reject", {"version": 4})

    assert (late.status_code, late.json()["code"]) == (409, "offer_state")


def test_offer_goes_to_the_new_customer_of_the_case_when_the_person_says_so() -> None:
    known, panel = offer(), Panel(boss())
    school = customer("Szkoła (przykład)")
    give_customer(known.case_id, school.pk)
    address, body = f"/{known.pk}", {"content": content(boss().pk, line())}

    kept = panel.ask("put", address, {"version": 1, **body}).json()
    taken = panel.ask("put", address, {"version": 2, "takes_customer_of_case": True, **body}).json()

    assert (kept["row"]["customer"], kept["customer_changed"]) == (None, True)
    assert (taken["row"]["customer"]["id"], taken["customer_changed"]) == (str(school.pk), False)


def test_offer_valid_for_more_than_a_year_is_refused_with_a_reason() -> None:
    known, panel = offer(), Panel(boss())

    answer = panel.ask(
        "post", f"/{known.pk}/preview", content(boss().pk, line(), valid_until="2028-01-15")
    )

    assert (answer.status_code, answer.json()["code"]) == (400, "offer_valid_too_long")
    assert answer.json()["title"] == "Oferta może być ważna najwyżej rok."


def test_checked_cost_gets_the_date_of_today() -> None:
    known, panel = offer(), Panel(boss())
    costs = {"purchase_net": "60.00", "supplier": "", "valid_to": None, "note": ""}

    seen = panel.ask(
        "post",
        f"/{known.pk}/preview",
        content(boss().pk, line(costs={**costs, "is_checked": True})),
    )

    assert seen.json()["variants"][0]["lines"][0]["costs"]["since"] == "2027-01-14"


def test_offer_for_another_customer_is_not_sent_and_says_what_to_do() -> None:
    known, panel = written(), Panel(boss())
    give_customer(known.case_id, customer("Szkoła (przykład)").pk)

    refusal = panel.ask("post", f"/{known.pk}/sent", {"version": 2}, key="k1")

    assert (refusal.status_code, refusal.json()["code"]) == (409, "offer_customer_changed")
    assert "innego klienta" in refusal.json()["title"]


def test_new_version_asked_for_twice_is_one() -> None:
    known, panel = sent(), Panel(boss())

    answers = [
        panel.ask("post", f"/{known.pk}/versions", {"version": 3}, key="k1") for _ in range(2)
    ]

    assert [one.status_code for one in answers] == [200, 200]
    assert [one.json()["content"]["number"] for one in answers] == [2, 2]


def test_card_and_list_say_who_has_sent_the_offer() -> None:
    known, panel = sent(), Panel(boss())

    shown, row = panel.read(f"/{known.pk}").json(), panel.ask("post", "/search").json()["rows"][0]

    names = {shown["content"]["sent_by_name"], shown["row"]["sent_by_name"], row["sent_by_name"]}
    assert names == {boss().full_name}
