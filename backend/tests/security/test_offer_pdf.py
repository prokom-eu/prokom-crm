"""Nobody takes a clean PDF before the approval, nor a PDF of somebody else's offer (1.16, KA 6)."""

import os
from datetime import timedelta
from io import BytesIO

import pytest
from pypdf import PdfReader

from apps.offers.application import errors
from apps.offers.application.commands import start_version
from apps.offers.application.dto import CostsData
from apps.offers.application.page import page_for_customer
from apps.offers.application.printing import clean_pdf, draft_pdf
from apps.offers.application.printout import printed
from apps.offers.infrastructure.weasyprint_pdf import WeasyPrintPdf
from apps.offers.models import Offer
from apps.offers.tests.api import Panel
from apps.offers.tests.builders import (
    approved,
    offer,
    offer_in,
    saying,
    sent,
    typed,
    waiting,
    write,
    written,
)
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.modules.tests.builders import turn
from core.permissions.application.records import RecordDeniedError
from core.permissions.roles import Role
from tests.company import as_, boss, customer, seller
from tests.goods import TODAY, pln
from tests.work import give_customer, led_by

pytestmark = pytest.mark.django_db


def has_engine() -> bool:
    try:
        WeasyPrintPdf().render("<p>Test</p>")
    except errors.PdfEngineMissingError:
        return False
    return True


# why: Windows has no Pango. In CI nothing may be skipped, so there a missing engine is an error.
real = pytest.mark.skipif("CI" not in os.environ and not has_engine(), reason="no Pango here")


def refusal(panel: Panel, known: Offer, number: int = 1) -> str:
    answer = panel.ask("get", f"/{known.pk}/versions/{number}/pdf")
    assert answer.status_code == 409
    return str(answer.json()["code"])


@pytest.mark.parametrize("prepared", [written, waiting])
def test_api_gives_no_clean_pdf_before_the_approval(prepared: object) -> None:
    known = prepared()  # type: ignore[operator]  # why: one of two builders
    panel = Panel(boss())

    assert refusal(panel, known) == "offer_not_approved"
    assert panel.ask("get", f"/{known.pk}/versions/1/draft-pdf").status_code == 200


def test_change_of_an_approved_offer_and_a_new_version_close_the_door_again() -> None:
    changed, renewed = approved(), sent()
    write(boss(), changed, saying(typed(price="99.00")))
    start_version(as_(boss()), offer_id=renewed.pk, version=3)

    panel = Panel(boss())
    assert refusal(panel, changed) == "offer_not_approved"
    assert refusal(panel, renewed, number=2) == "offer_not_approved"
    assert panel.ask("get", f"/{renewed.pk}/versions/1/pdf").status_code == 200


@pytest.mark.parametrize("read", [clean_pdf, draft_pdf])
def test_offer_of_another_line_has_no_pdf(read: object) -> None:
    known = approved(valid_until=TODAY + timedelta(days=7))
    outsider = seller(BusinessLine.SHOPS, email="obca@example.test")

    with pytest.raises(RecordDeniedError):
        read(outsider, known.pk, 1)  # type: ignore[operator]  # why: one of two functions
    with pytest.raises(RecordDeniedError):
        read(boss(), known.pk, 2)  # type: ignore[operator]  # why: as above


def test_person_who_may_not_see_the_customer_gets_a_page_without_them() -> None:
    buyer = customer("Pensjonat Świerk (przykład)", BusinessLine.BUSINESS)
    case = led_by(boss(), BusinessLine.BUSINESS)
    give_customer(case.pk, buyer.pk)
    known = offer_in(case.pk)
    write(boss(), known, saying(typed()))

    assert buyer.name in text_of(boss(), known)
    turn("customers", on=False)
    assert buyer.name not in text_of(boss(), known)


def text_of(user: StaffUser, known: Offer) -> str:
    return draft_pdf(user, known.pk, 1).content.read().decode()


def test_shop_assistant_without_the_right_to_offers_gets_nothing() -> None:
    known = approved()

    answer = Panel(seller(role=Role.TIME_ONLY)).ask("get", f"/{known.pk}/versions/1/draft-pdf")

    assert answer.status_code == 403


@real
def test_text_of_a_real_pdf_says_what_is_sold_and_nothing_of_ours() -> None:
    """KA 1. The same words as in the HTML, and no cost, profit, supplier or note."""
    known = offer()
    costs = CostsData(purchase_net=pln("123.45"), supplier="Hurtownia Tajna", note="Rabat tajny")
    product = typed("Żółta łódź ćwiczebna", price="150.00", costs=costs)
    write(boss(), known, saying(product, terms="Płatność: 7 dni"))

    made = WeasyPrintPdf().render(printed(page_for_customer(known.versions.get()), is_draft=True))
    reader = PdfReader(BytesIO(made))
    text = " ".join(" ".join(page.extract_text() for page in reader.pages).split())

    for expected in (known.number, "Żółta łódź ćwiczebna", "150,00", "184,50", "7 dni", "Projekt"):
        assert expected in text
    for secret in ("123,45", "26,55", "17,70", "21,51", "Hurtownia Tajna", "Rabat tajny"):
        assert secret not in text


@real
def test_engine_opens_no_address_and_no_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """A page with a foreign address must not make the server ask for it."""
    asked: list[str] = []
    monkeypatch.setattr("socket.socket.connect", lambda _, address: asked.append(str(address)))
    addresses = ("http://127.0.0.1:9/x.png", "file:///etc/passwd")
    html = "".join(f'<img src="{one}"><link rel="attachment" href="{one}">' for one in addresses)

    made = WeasyPrintPdf().render(f"<body>Tekst{html}</body>")

    assert made.startswith(b"%PDF")
    assert b"EmbeddedFile" not in made
    assert asked == []
