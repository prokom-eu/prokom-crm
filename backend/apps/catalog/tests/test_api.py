"""The catalog and the price list as the panel sees them (step 1.12)."""

from typing import Any

import pytest
import time_machine

from apps.catalog.models import Product
from apps.catalog.tests.builders import EAN, TODAY, boss, bundle, priced, service
from core.auth.tests.builders import NOW, staff
from core.auth.tests.panel import Panel
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db
ROUTER = {"name": "Router", "ean": EAN, "parameters": [{"name": "Wi-Fi", "value": "6"}]}
WHOLE = {**ROUTER, "vat_rate": "8", "unit": "kpl."}
PRICE = {"net": "100.00", "source": "MANUAL", "valid_from": "2027-01-14"}
RATE = {"net": "150.00", "cost_net": "62.00", "minutes": 60}
COST_FIELDS = {"current_price_id", "prices", "cost_net", "supplier", "purchase_price"}


@pytest.fixture(autouse=True)
def now() -> Any:
    with time_machine.travel(NOW, tick=False):
        yield


def panel(role: Role = Role.OWNER) -> Panel:
    return Panel(boss() if role == Role.OWNER else staff(role=role), "/api/v1/catalog")


def names_in(answer: Any) -> set[str]:
    """Names of fields at every level."""
    if isinstance(answer, dict):
        return set(answer).union(*map(names_in, answer.values()))
    return set().union(*map(names_in, answer)) if isinstance(answer, list) else set()


def test_from_a_new_product_to_its_price() -> None:
    sales = panel(Role.SALES)
    added = sales.ask("post", "/products", ROUTER)
    assert added.status_code == 201, added.content
    address = f"/products/{added.json()['id']}"

    price = sales.ask("post", f"{address}/prices", {**PRICE, "supplier": "Hurtownia"})
    changed = sales.ask("put", address, {"version": 1, "product": {**WHOLE, "name": "Router Beta"}})

    assert (price.status_code, changed.status_code) == (201, 204)
    assert sales.read(address).json() == {
        "id": added.json()["id"],
        "version": 2,
        "name": "Router Beta",
        "brand": "",
        "maker_symbol": "",
        "ean": EAN,
        "ean_is_valid": True,
        "category": "",
        "unit": "kpl.",
        "vat_rate": "8",
        "parameters": [{"name": "Wi-Fi", "value": "6"}],
        "prices": [
            {
                "id": price.json()["id"],
                "net": "100.00",
                "currency": "PLN",
                "supplier": "Hurtownia",
                "source": "MANUAL",
                "valid_from": "2027-01-14",
                "valid_to": None,
            }
        ],
        "current_price_id": price.json()["id"],
    }
    page = sales.read("/products?text=beta").json()
    assert ([row["name"] for row in page["rows"]], page["has_more"]) == (["Router Beta"], False)
    assert sales.read(f"/products?after={added.json()['id']}").json()["rows"] == []


def test_person_without_the_right_to_costs_gets_no_field_about_them() -> None:
    product = priced("100.00", supplier="Hurtownia")
    service()
    bundle()
    shop = panel(Role.SHOP)

    answers = [
        shop.read(address)
        for address in ("/products", f"/products/{product.pk}", "/services", "/bundles")
    ]

    assert [answer.status_code for answer in answers] == [200] * 4
    assert not names_in([answer.json() for answer in answers]) & COST_FIELDS
    assert b"62.00" not in answers[2].content


def test_price_list_with_a_new_rate_from_tomorrow() -> None:
    owner = panel()
    data = {"name": "Montaż kamery", "unit": "punkt", "line": "INSTALACJE"}
    added = owner.ask("post", "/services", {"service": data, "rate": RATE})
    assert added.status_code == 201, added.content
    address = f"/services/{added.json()['id']}"

    tomorrow = owner.ask(
        "post", f"{address}/rates", {"valid_from": "2027-01-15", "rate": {**RATE, "net": "170.00"}}
    )
    changed = owner.ask(
        "put",
        address,
        {"version": 1, "service": {**data, "vat_rate": "8", "description": "z konfiguracją"}},
    )

    assert (tomorrow.status_code, changed.status_code) == (201, 204)
    (shown,) = owner.read("/services").json()["services"]
    assert (shown["net"], shown["cost_net"], shown["minutes"]) == ("150.00", "62.00", 60)
    assert (shown["line"], shown["description"]) == (data["line"], "z konfiguracją")
    (later,) = owner.read("/services?day=2027-01-15&line=INSTALACJE").json()["services"]
    assert later["net"] == "170.00"
    assert owner.read("/services?line=BIZNES").json() == {"services": []}


def test_bundle_from_the_panel() -> None:
    product, work = priced(), service()
    owner = panel()
    items = [
        {"product_id": str(product.pk), "quantity": "2"},
        {"service_id": str(work.pk), "quantity": "1.5"},
    ]

    added = owner.ask("post", "/bundles", {"name": "Kasa na start", "items": items})
    changed = owner.ask(
        "put",
        f"/bundles/{added.json()['id']}",
        {"version": 1, "name": "Kasa z montażem", "items": items},
    )

    assert (added.status_code, changed.status_code) == (201, 204)
    (shown,) = owner.read("/bundles").json()["bundles"]
    assert (shown["name"], shown["version"]) == ("Kasa z montażem", 2)
    assert [item["quantity"] for item in shown["items"]] == ["2", "1.5"]


def test_import_twice_and_a_file_with_a_mistake() -> None:
    sales = panel(Role.SALES)
    file = {"products": [{**ROUTER, "key": "101"}, {"key": "102", "name": "Kamera", "ean": "1"}]}
    wrong = {
        "products": [
            {"key": "103", "name": "Dobry"},
            {"key": "104", "name": "Zły", "vat_rate": "22"},
        ]
    }

    first, second = sales.ask("post", "/imports", file), sales.ask("post", "/imports", file)
    refused = sales.ask("post", "/imports", wrong)

    assert first.json() == {"added": 2, "skipped": 0, "wrong_eans": 1}
    assert second.json() == {"added": 0, "skipped": 2, "wrong_eans": 0}
    assert (refused.status_code, refused.json()["reasons"]) == (400, ["2:unknown_vat_rate"])
    assert Product.objects.count() == 2


@pytest.mark.parametrize("net", [100.0, 100, "100.005", "sto", "NaN", "99999999999.00", None])
def test_amount_is_a_text_with_at_most_two_places(net: object) -> None:
    product = priced()

    answer = panel().ask("post", f"/products/{product.pk}/prices", {**PRICE, "net": net})

    assert answer.status_code == 400
    assert set(answer.json()["errors"]) == {"net"}


def test_shop_looks_but_does_not_change() -> None:
    product, work = priced(), service()
    shop = panel(Role.SHOP)

    answers = [
        shop.ask("post", "/products", ROUTER),
        shop.ask("put", f"/products/{product.pk}", {"version": 1, "product": ROUTER}),
        shop.ask("post", f"/products/{product.pk}/prices", PRICE),
        shop.ask("post", "/imports", {"products": [{"key": "1", "name": "x"}]}),
        shop.ask("post", f"/services/{work.pk}/rates", RATE),
        shop.ask("post", "/bundles", {"name": "x", "items": []}),
    ]

    assert [answer.status_code for answer in answers] == [403] * 6
    assert Product.objects.get().version == 1


def test_day_of_the_price_list_is_the_day_in_the_company() -> None:
    service()

    # 23:30 UTC a day earlier is already the day of the company.
    with time_machine.travel(f"{TODAY.replace(day=13)}T23:30:00+00:00", tick=False):
        shown = panel().read("/services").json()["services"]

    assert len(shown) == 1


def test_change_does_not_quietly_bring_the_usual_rate_of_vat_back() -> None:
    product, work = priced(), service()
    owner = panel()

    answers = [
        owner.ask("put", f"/products/{product.pk}", {"version": 1, "product": {"name": "x"}}),
        owner.ask(
            "put",
            f"/services/{work.pk}",
            {"version": 1, "service": {"name": "x", "unit": "szt."}},
        ),
    ]

    assert [set(answer.json()["errors"]) for answer in answers] == [
        {"product.vat_rate", "product.unit"},
        {"service.vat_rate"},
    ]
