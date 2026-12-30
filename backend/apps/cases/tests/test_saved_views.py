"""Filters of the cases that a person keeps under a name (docs/06, "Zapisane widoki")."""

from typing import Any

import pytest

from apps.cases.models import SavedView
from apps.cases.tests.api import Panel
from apps.customers.tests.builders import boss, seller
from core.auth.tests.builders import staff
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db
MINE: dict[str, object] = {
    "name": "Moje w firmach",
    "layout": "list",
    "line": "BIZNES",
    "whose": "MINE",
    "state": "OPEN",
}


def names(panel: Panel) -> list[str]:
    return [view["name"] for view in panel.read("/views").json()["views"]]


def test_view_comes_back_as_it_was_saved() -> None:
    panel = Panel(seller())

    answer = panel.ask("put", "/views", MINE)

    [saved] = panel.read("/views").json()["views"]
    assert answer.status_code == 204
    assert saved == {**MINE, "id": saved["id"]}


def test_view_of_all_lines_has_no_line() -> None:
    panel = Panel(seller())

    panel.ask("put", "/views", {**MINE, "line": None})

    assert panel.read("/views").json()["views"][0]["line"] is None


def test_the_same_name_replaces_the_view_instead_of_adding_another() -> None:
    panel = Panel(seller())
    panel.ask("put", "/views", MINE)

    panel.ask("put", "/views", {**MINE, "name": "  Moje w firmach ", "state": "WON"})

    [saved] = panel.read("/views").json()["views"]
    assert saved["state"] == "WON"


def test_views_are_in_the_order_of_names() -> None:
    panel = Panel(seller())
    for name in ("Wygrane", "Do wzięcia"):
        panel.ask("put", "/views", {**MINE, "name": name})

    assert names(panel) == ["Do wzięcia", "Wygrane"]


def test_removed_view_is_gone_also_when_two_windows_remove_it() -> None:
    panel = Panel(seller())
    panel.ask("put", "/views", MINE)
    address = f"/views/{SavedView.objects.get().pk}"

    assert panel.ask("delete", address).status_code == 204
    assert panel.ask("delete", address).status_code == 204
    assert names(panel) == []


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", " "),
        ("name", "x" * 61),
        ("layout", "map"),
        ("line", "KOSMOS"),
        ("whose", "ANNA"),
        ("state", "LATE"),
        ("text", "Nowak"),
        ("user", "00000000-0000-0000-0000-000000000000"),
    ],
)
def test_unknown_field_or_value_saves_nothing(field: str, value: object) -> None:
    panel = Panel(seller())

    answer = panel.ask("put", "/views", {**MINE, field: value})

    assert answer.status_code == 400
    assert field in answer.json()["errors"]
    assert names(panel) == []


def test_no_more_views_than_fit_above_the_list_but_the_old_ones_still_change() -> None:
    panel = Panel(seller())
    for number in range(12):
        panel.ask("put", "/views", {**MINE, "name": f"Widok {number}"})

    refused = panel.ask("put", "/views", MINE)
    changed = panel.ask("put", "/views", {**MINE, "name": "Widok 3", "state": "LOST"})

    assert (refused.status_code, refused.json()["code"]) == (409, "too_many_saved_views")
    assert changed.status_code == 204
    assert SavedView.objects.count() == 12


def test_views_of_one_person_are_nobody_elses() -> None:
    anna, owner = Panel(seller()), Panel(boss())
    anna.ask("put", "/views", MINE)
    hers = SavedView.objects.get()

    owner.ask("put", "/views", {**MINE, "state": "WON"})
    ignored = owner.ask("delete", f"/views/{hers.pk}")

    hers.refresh_from_db()
    assert ignored.status_code == 204
    assert hers.state == "OPEN"
    assert names(anna) == names(owner) == ["Moje w firmach"]


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_person_without_cases_has_no_views(method: str) -> None:
    panel = Panel(staff(role=Role.SHOP))
    address = "/views/00000000-0000-0000-0000-000000000000" if method == "delete" else "/views"

    answer: Any = panel.read(address) if method == "get" else panel.ask(method, address, MINE)

    assert answer.status_code == 403
