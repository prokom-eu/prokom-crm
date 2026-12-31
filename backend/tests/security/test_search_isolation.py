"""One field asks every app, so one forgotten right would open them all (step 1.10, KA 1 and 6)."""

import io
import logging

import pytest

from apps.capture.application.dto import DraftData
from apps.capture.models import Draft
from apps.cases.models import Case
from apps.customers.models import Customer
from core.auth.models import StaffUser
from core.auth.tests.builders import staff
from core.auth.tests.panel import Panel
from core.domain.lines import BusinessLine
from core.modules.tests.builders import turn
from core.permissions.roles import Role
from core.search.registry import search_sources
from tests.company import ANNA, boss, customer, seller
from tests.work import draft_of, led_by

pytestmark = pytest.mark.django_db
WORD = "Pensjonat"
HIDDEN = "Hurtowniazmyslona"


def everything(anna: StaffUser) -> dict[str, Customer | Case | Draft]:
    card = customer(f"{WORD} Zmyślony", person=ANNA)
    return {
        "customer": card,
        "case": led_by(anna, title=f"{WORD} pyta o kamery", customer_id=card.pk),
        "draft": draft_of(anna, DraftData(text=f"{WORD} dzwonił")),
    }


def asked(panel: Panel, text: str) -> set[str]:
    answer = panel.ask("post", "/search", {"text": text})
    assert answer.status_code == 200
    return {hit["kind"] for hit in answer.json()["hits"]}


def kinds(user: StaffUser) -> set[str]:
    return asked(Panel(user, "/api/v1"), WORD)


def test_every_source_has_its_record_in_these_tests() -> None:
    assert {source.kind for source in search_sources} == set(everything(seller()))


def test_person_of_another_line_finds_nothing() -> None:
    anna = seller()
    known = everything(anna)

    assert kinds(anna) == set(known)
    assert kinds(seller(BusinessLine.SHOPS, email="sklep@example.test")) == set()


def test_shop_finds_nothing_and_who_counts_time_does_not_even_ask() -> None:
    everything(seller())

    assert kinds(staff("inna@example.test", role=Role.SHOP)) == set()
    teren = Panel(staff("teren@example.test", role=Role.TIME_ONLY), "/api/v1")
    assert teren.ask("post", "/search", {"text": WORD}).status_code == 403


def test_draft_is_between_two_people() -> None:
    everything(seller())

    assert "draft" not in kinds(seller(email="piotr@example.test"))


@pytest.mark.parametrize("module", ["customers", "cases", "capture"])
def test_module_turned_off_is_not_searched(module: str) -> None:
    anna = seller()
    everything(anna)
    kind = {"customers": "customer", "cases": "case", "capture": "draft"}[module]

    turn(module, on=False)

    assert kind not in kinds(anna)


def test_owner_of_the_system_finds_also_what_others_have_written() -> None:
    everything(seller())

    assert kinds(boss()) == {"customer", "case", "draft"}


@pytest.mark.parametrize("text", ["??", "--", "...", "Іван", "%%", "\\\\"])
def test_text_without_any_letter_we_know_finds_nothing(text: str) -> None:
    anna = seller()
    everything(anna)

    assert asked(Panel(anna, "/api/v1"), text) == set()


def test_answer_has_only_what_the_bar_shows() -> None:
    anna = seller()
    everything(anna)

    hits = Panel(anna, "/api/v1").ask("post", "/search", {"text": WORD}).json()["hits"]

    assert {name for hit in hits for name in hit} == {"kind", "id", "title", "detail"}


def test_a_hit_does_not_give_away_what_is_only_on_the_card() -> None:
    """A hit on a note or a reason would say what somebody has written there (S44)."""
    anna = seller()
    known = everything(anna)
    Customer.objects.filter(pk=known["customer"].pk).update(how_to_talk=HIDDEN)
    Case.objects.filter(pk=known["case"].pk).update(
        description=HIDDEN, next_step=HIDDEN, estimated_net="98765.43"
    )

    panel = Panel(anna, "/api/v1")
    assert asked(panel, WORD) == set(known)
    assert asked(panel, HIDDEN) == set()
    assert asked(panel, "98765") == set()


def test_text_stays_out_of_the_logs_and_of_the_address(monkeypatch: pytest.MonkeyPatch) -> None:
    anna = seller()
    panel = Panel(anna, "/api/v1")
    output = io.StringIO()
    handler = logging.getHandlerByName("console")
    assert isinstance(handler, logging.StreamHandler)
    monkeypatch.setattr(handler, "stream", output)
    monkeypatch.setattr(logging.getLogger(), "level", logging.DEBUG)

    panel.ask("post", "/search", {"text": HIDDEN})
    refused = panel.ask("post", "/search", {"text": HIDDEN * 20})

    assert refused.status_code == 400
    assert HIDDEN not in refused.content.decode()
    assert HIDDEN not in output.getvalue()
    assert panel.read(f"/search?text={HIDDEN}").status_code == 405
