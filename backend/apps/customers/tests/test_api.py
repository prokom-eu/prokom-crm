"""Cards of customers as the panel sees them (step 1.1)."""

import pytest
import time_machine

from apps.customers.application.commands import give_consent, merge_customers
from apps.customers.models import Customer, DuplicateCandidate
from apps.customers.tests.api import HOTEL, Panel
from apps.customers.tests.builders import (
    ANNA,
    BUSINESS,
    NIP,
    SHOPS,
    YES,
    address_of,
    as_,
    boss,
    customer,
    duplicates,
    seller,
)
from core.auth.tests.builders import NOW
from core.domain.ids import new_id
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


def test_from_a_new_customer_to_the_whole_card() -> None:
    with time_machine.travel(NOW, tick=False):
        anna = seller()
        panel = Panel(anna)
        added = panel.ask(
            "post",
            data={
                "card": {**HOTEL, "nip": "123-456-32-18"},
                "owner_id": str(anna.pk),
                "person": {"first_name": "Jan", "phone": "600 000 000"},
            },
        )
        assert added.status_code == 201, added.content
        address = f"/{added.json()['id']}"
        person = panel.read(address).json()["people"][0]
        consent = {
            "channel": "SMS",
            "purpose": "REMINDERS",
            "source": "BY_PHONE",
            "text_version": "2027-01",
            "given_at": NOW.isoformat(),
            "given_for": "+48600000000",
        }
        given = panel.ask("post", f"/people/{person['id']}/consents", consent)
        assert given.status_code == 201, given.content
        place = panel.ask("post", f"{address}/addresses", {"kind": "DELIVERY", "city": "Rabka"})
        assert place.status_code == 201

        card = panel.read(address).json()

    assert card == {
        "id": added.json()["id"],
        "version": 3,
        "state": "ACTIVE",
        "kind": "COMPANY",
        "name": "Hotel Halny",
        "short_name": "",
        "nip": NIP,
        "regon": "",
        "lines": ["BIZNES"],
        "source": "UNKNOWN",
        "how_to_talk": "",
        "owner_id": str(anna.pk),
        "owner_name": anna.full_name,
        "referred_by": None,
        "payer": None,
        "people": [
            {
                "id": person["id"],
                "first_name": "Jan",
                "last_name": "",
                "role": "",
                "phone": "+48600000000",
                "email": "",
                "is_main": True,
                "consents": [
                    {
                        "id": given.json()["id"],
                        **consent,
                        "given_at": "2027-01-14T10:00:00+01:00",
                        "withdrawn_at": None,
                        "ended_by_new_address": False,
                    }
                ],
            }
        ],
        "addresses": [
            {
                "id": place.json()["id"],
                "kind": "DELIVERY",
                "street": "",
                "postal_code": "",
                "city": "Rabka",
            }
        ],
        "undoable_merge": None,
    }


def test_old_card_on_the_screen_is_409_and_does_not_undo_the_work_of_others() -> None:
    panel, added = Panel(boss()), customer()
    change = {"version": 1, "card": {**HOTEL, "name": "Pierwsza"}}
    assert panel.ask("put", f"/{added.pk}", change).status_code == 204

    late = panel.ask("put", f"/{added.pk}", {"version": 1, "card": HOTEL})

    assert (late.status_code, late.json()["code"]) == (409, "customer_changed")
    assert Customer.objects.get().name == "Pierwsza"


def test_people_consents_owner_and_archive() -> None:
    panel, anna = Panel(boss()), seller()
    added = customer(person=ANNA)
    person = f"/people/{added.contacts.get().pk}"

    changed = {
        "customer_id": str(added.pk),
        "version": 2,
        "person": {"first_name": "Maria"},
    }
    assert panel.ask("post", f"/{added.pk}/people", {"first_name": "Ewa"}).status_code == 201
    assert panel.ask("put", person, changed).status_code == 204
    assert panel.ask("put", f"/{added.pk}/owner", {"owner_id": str(anna.pk)}).status_code == 204
    assert panel.ask("post", f"/{added.pk}/archive", {}).status_code == 204

    card = panel.read(f"/{added.pk}").json()
    assert (card["state"], card["owner_id"]) == ("ARCHIVED", str(anna.pk))
    assert {one["first_name"] for one in card["people"]} == {"Maria", "Ewa"}


def test_two_cards_become_one_and_two_again() -> None:
    panel, pair = Panel(boss()), duplicates()
    first, second = str(pair.first_id), str(pair.second_id)
    (question,) = panel.read("/duplicates").json()["pairs"]
    assert (question["first"]["id"], question["reasons"]) == (first, ["NIP"])

    merge = panel.ask("post", f"/{first}/merge", {"target_id": second, "taken": ["name"]})

    assert merge.status_code == 201, merge.content
    assert panel.read(f"/{first}").json()["id"] == second
    happened = panel.read(f"/{second}/timeline").json()["events"]
    assert happened[0]["type"] == "customer.merged"
    assert happened[0]["details"] == {
        "before": {"lines": ["BIZNES"]},
        "after": {"lines": ["BIZNES"]},
        "data": {"from_id": first},
    }
    older = panel.read(f"/{second}/timeline?before={happened[0]['id']}").json()
    assert older == {"events": happened[1:], "has_more": False}
    assert panel.read(f"/{second}").json()["undoable_merge"] == {
        "id": merge.json()["id"],
        "source": {"id": first, "name": "Karczma Watra"},
    }

    assert panel.ask("delete", f"/merges/{merge.json()['id']}").status_code == 204
    assert panel.read(f"/{first}").json()["id"] == first
    dismissed = panel.ask("post", f"/duplicates/{question['id']}/dismiss", {})
    assert dismissed.status_code == 204
    assert panel.read("/duplicates").json() == {"pairs": [], "has_more": False}


def test_search_finds_by_phone_and_pages() -> None:
    customer("Hotel Halny", person=ANNA)
    customer("Karczma")
    panel = Panel(boss())

    found = panel.ask("post", "/search", {"text": "600 000 000"}).json()

    assert [row["name"] for row in found["rows"]] == ["Hotel Halny"]
    assert not found["has_more"]
    first, second = panel.ask("post", "/search", {}).json()["rows"]
    after = {"id": first["id"], "name": first["name"]}
    assert panel.ask("post", "/search", {"after": after}).json()["rows"] == [second]


def test_foreign_customer_is_refused_everywhere_and_looks_like_a_missing_one() -> None:
    anna = seller(BUSINESS)
    foreign = customer("Sklep", SHOPS, person=ANNA)
    mine = customer("Hotel")
    person = f"/people/{foreign.contacts.get().pk}"
    consent = {
        "channel": "EMAIL",
        "purpose": "REMINDERS",
        "source": "BY_PHONE",
        "text_version": "1",
        "given_at": NOW.isoformat(),
        "given_for": "anna@przyklad.pl",
    }
    given = give_consent(as_(boss()), contact_id=foreign.contacts.get().pk, consent=YES)
    copy = customer("Sklep", SHOPS)
    pair = DuplicateCandidate.objects.get()
    merge = merge_customers(as_(boss()), source_id=copy.pk, target_id=customer("Kiosk", SHOPS).pk)
    panel = Panel(anna)
    missing = panel.read(f"/{new_id()}")
    place = f"/addresses/{address_of(foreign).pk}"
    on_card = {"customer_id": str(foreign.pk), "version": 1}
    card = {"version": 1, "card": HOTEL}
    pointing = {**HOTEL, "payer": str(foreign.pk)}

    answers = [
        panel.read(f"/{foreign.pk}"),
        panel.read(f"/{foreign.pk}/timeline"),
        panel.ask("put", f"/{foreign.pk}", card),
        panel.ask("put", f"/{foreign.pk}/owner", {"owner_id": str(anna.pk)}),
        panel.ask("post", f"/{foreign.pk}/archive", {}),
        panel.ask("post", f"/{foreign.pk}/people", {"first_name": "Ewa"}),
        panel.ask("post", f"/{foreign.pk}/addresses", {"kind": "DELIVERY", "city": "Rabka"}),
        panel.ask(
            "put",
            person,
            {
                "customer_id": str(foreign.pk),
                "version": 1,
                "person": {"first_name": "Ewa"},
            },
        ),
        panel.ask("put", place, {**on_card, "address": {"kind": "DELIVERY", "city": "Rabka"}}),
        panel.ask("post", f"{place}/remove", on_card),
        panel.ask("post", f"{person}/consents", consent),
        panel.ask("delete", f"/consents/{given}"),
        panel.ask("post", f"/duplicates/{pair.pk}/dismiss", {}),
        panel.ask("delete", f"/merges/{merge}"),
        panel.ask("post", f"/{foreign.pk}/merge", {"target_id": str(mine.pk)}),
        panel.ask("post", f"/{mine.pk}/merge", {"target_id": str(foreign.pk)}),
        panel.ask("put", f"/{mine.pk}", {"version": 1, "card": pointing}),
    ]

    assert [answer.status_code for answer in answers] == [403] * len(answers)
    assert {answer.content for answer in answers} == {missing.content}


def test_address_is_corrected_and_removed() -> None:
    panel, hotel = Panel(seller()), customer()
    place = address_of(hotel)

    def on_card() -> dict[str, object]:
        version = panel.read(f"/{hotel.pk}").json()["version"]
        return {"customer_id": str(hotel.pk), "version": version}

    corrected = {"kind": "HEADQUARTERS", "city": "Zakopane", "street": "Próbna 2"}
    put = panel.ask("put", f"/addresses/{place.pk}", {**on_card(), "address": corrected})
    assert put.status_code == 204, put.content
    [shown] = panel.read(f"/{hotel.pk}").json()["addresses"]
    assert shown == {"id": str(place.pk), "postal_code": "", **corrected}

    assert panel.ask("post", f"/addresses/{place.pk}/remove", on_card()).status_code == 204
    assert panel.read(f"/{hotel.pk}").json()["addresses"] == []


def test_shop_assistant_has_no_customers() -> None:
    panel = Panel(seller(role=Role.SHOP))
    added = customer()

    assert panel.read(f"/{added.pk}").status_code == 403
    assert panel.ask("post", "/search", {}).status_code == 403


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"nip": "1234563219"}, "invalid_nip"),
        ({"regon": "123"}, "invalid_regon"),
        ({"name": "  "}, "invalid"),
        ({"lines": []}, "invalid"),
        ({"lines": ["BIZNES", "BIZNES"]}, "invalid"),
        ({"lines": ["INNA"]}, "invalid"),
        ({"state": "MERGED"}, "invalid"),
    ],
)
def test_wrong_card_is_400(change: dict[str, object], code: str) -> None:
    who = boss()
    data = {"card": {**HOTEL, **change}, "owner_id": str(who.pk)}

    answer = Panel(who).ask("post", data=data)

    assert (answer.status_code, answer.json()["code"]) == (400, code)
    assert not Customer.objects.exists()


def test_one_click_repeated_adds_one_customer() -> None:
    who = boss()
    panel, data = Panel(who), {"card": HOTEL, "owner_id": str(who.pk)}

    first = panel.ask("post", data=data, key="one click")
    second = panel.ask("post", data=data, key="one click")

    assert first.json() == second.json()
    assert Customer.objects.count() == 1


def test_wrong_fields_of_the_card_are_named_one_by_one() -> None:
    data = {"card": {**HOTEL, "name": "", "lines": ["INNA"]}, "owner_id": str(boss().pk)}

    errors = Panel(boss()).ask("post", data=data).json()["errors"]

    assert errors.keys() == {"card.name", "card.lines.0"}


def test_screen_knows_whom_to_choose_and_which_cards_are_alike() -> None:
    anna, pair = seller(), duplicates()
    panel = Panel(anna)

    owners = panel.read("/owners").json()["owners"]
    assert {"id": str(anna.pk), "name": anna.full_name, "lines": ["BIZNES"]} in owners
    assert len(panel.read(f"/duplicates?customer={pair.first_id}").json()["pairs"]) == 1
    assert panel.read(f"/duplicates?customer={new_id()}").json()["pairs"] == []
    assert panel.read("/duplicates?customer=x").status_code == 400


def test_call_from_the_system_is_on_the_timeline_once() -> None:
    hotel = customer("Hotel Halny", person=ANNA)
    panel = Panel(boss())

    for _ in range(2):
        noted = panel.ask(
            "post", f"/{hotel.pk}/calls", {}, key="0190f0a0-0000-7000-8000-000000000001"
        )
        assert noted.status_code == 204, noted.content

    events = panel.read(f"/{hotel.pk}/timeline").json()["events"]
    assert [one["type"] for one in events].count("customer.called") == 1
