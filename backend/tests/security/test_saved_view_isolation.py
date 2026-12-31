"""Filters that one person keeps concern nobody else (docs/21 §2, step 1.6)."""

from collections.abc import Callable
from typing import Any

import pytest

from apps.cases.application.saved_views import ViewData, remove_view, save_view, saved_views
from apps.cases.domain.progress import CaseState
from apps.cases.domain.screen import CaseLayout, CaseWhose
from apps.cases.models import SavedView
from core.auth.application.locking import AccountChangedError
from core.auth.models import StaffUser
from core.auth.tests.builders import staff
from core.auth.tests.panel import Panel
from core.domain.ids import new_id
from core.permissions.application.access import AccessDeniedError
from core.permissions.roles import Role
from tests.company import boss, seller

pytestmark = pytest.mark.django_db
CASES = "/api/v1/cases"
MINE: dict[str, object] = {
    "name": "Moje w firmach",
    "layout": "list",
    "line": "BIZNES",
    "whose": "MINE",
    "state": "OPEN",
}
VIEW = ViewData(layout=CaseLayout.LIST, line=None, whose=CaseWhose.MINE, state=CaseState.OPEN)


def names(panel: Panel) -> list[str]:
    return [view["name"] for view in panel.read("/views").json()["views"]]


def test_views_of_one_person_are_nobody_elses() -> None:
    anna, owner = Panel(seller(), CASES), Panel(boss(), CASES)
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
    panel = Panel(staff(role=Role.SHOP), CASES)
    address = "/views/00000000-0000-0000-0000-000000000000" if method == "delete" else "/views"

    answer: Any = panel.read(address) if method == "get" else panel.ask(method, address, MINE)

    assert answer.status_code == 403


@pytest.mark.parametrize(
    "ask",
    [
        saved_views,
        lambda user: save_view(user, "Moje", VIEW),
        lambda user: remove_view(user, new_id()),
    ],
)
def test_core_itself_refuses_a_person_without_cases(ask: Callable[[StaffUser], object]) -> None:
    with pytest.raises(AccessDeniedError):
        ask(staff(role=Role.SHOP))


def test_request_from_an_ended_session_saves_nothing() -> None:
    anna = seller()
    StaffUser.objects.filter(pk=anna.pk).update(session_version=anna.session_version + 1)

    with pytest.raises(AccountChangedError):
        save_view(anna, "Moje", VIEW)
    assert not SavedView.objects.exists()
