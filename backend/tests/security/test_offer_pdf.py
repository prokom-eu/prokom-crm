"""What a PDF of an offer gives away, and to whom (KA 1 of step 1.16).

That a clean one waits for the approval checks `test_offer_leaving.py`.
"""

import os
from collections.abc import Callable
from datetime import timedelta
from io import BytesIO
from pathlib import Path
from typing import Any, cast
from uuid import UUID

import pytest
from pypdf import PdfReader

from apps.offers.application import errors
from apps.offers.application.commands import mark_sent
from apps.offers.application.dto import CostsData
from apps.offers.application.page import page_for_customer
from apps.offers.application.printing import PrintedOffer, clean_pdf, draft_pdf
from apps.offers.application.printout import printed
from apps.offers.infrastructure.weasyprint_pdf import WeasyPrintPdf
from apps.offers.models import OfferPdf
from apps.offers.tests.api import Panel
from apps.offers.tests.builders import (
    approved,
    offer,
    offer_in,
    saying,
    typed,
    write,
)
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK, NOW
from core.domain.lines import BusinessLine
from core.events.application.deliveries import deliver_due
from core.modules.models import ModuleSwitch
from core.modules.tests.builders import turn
from core.permissions.application.records import RecordDeniedError
from core.permissions.roles import Role
from tests.company import as_, boss, customer, seller
from tests.goods import TODAY, pln
from tests.work import give_customer, led_by

pytestmark = pytest.mark.django_db


@pytest.fixture(scope="session")
def engine() -> WeasyPrintPdf:
    """Warm, because the first printout also loads the library.

    why: Windows has no Pango. In CI nothing may be skipped, so there a missing engine is an error.
    """
    made = WeasyPrintPdf()
    try:
        made.render("<p>Test</p>")
    except errors.PdfEngineMissingError:
        if "CI" in os.environ:
            raise
        pytest.skip("no Pango here")
    return made


def clean(user: StaffUser, offer_id: UUID, number: int) -> PrintedOffer:
    return clean_pdf(user, offer_id, number, now=NOW)


@pytest.mark.parametrize("read", [clean, draft_pdf])
def test_offer_of_another_line_has_no_pdf(
    read: Callable[[StaffUser, UUID, int], PrintedOffer],
) -> None:
    known = approved(valid_until=TODAY + timedelta(days=7))
    outsider = seller(BusinessLine.SHOPS, email="obca@example.test")

    with pytest.raises(RecordDeniedError):
        read(outsider, known.pk, 1)
    with pytest.raises(RecordDeniedError):
        read(boss(), known.pk, 2)


def test_person_who_may_not_see_the_customer_never_reads_them_here() -> None:
    """Neither in a draft, nor in a clean one, nor in the file kept for the customer."""
    buyer = customer("Pensjonat Świerk (przykład)", BusinessLine.BUSINESS)
    case = led_by(boss(), BusinessLine.BUSINESS)
    give_customer(case.pk, buyer.pk)
    known = offer_in(case.pk)
    write(boss(), known, saying(typed()))
    turn("customers", on=False)
    assert buyer.name not in text_of(draft_pdf(boss(), known.pk, 1))
    ModuleSwitch.objects.all().delete()
    mark_sent(as_(boss()), offer_id=known.pk, version=2)

    for is_kept in (False, True):
        assert OfferPdf.objects.exists() == is_kept
        assert buyer.name in text_of(clean(boss(), known.pk, 1))
        turn("customers", on=False)
        hidden = text_of(clean(boss(), known.pk, 1))
        assert buyer.name not in hidden
        # Nor the link, under which they would stand.
        assert "<svg" not in hidden
        ModuleSwitch.objects.all().delete()
        deliver_due(CLOCK)


def test_offer_for_a_customer_who_is_no_longer_in_the_case_gives_no_clean_pdf() -> None:
    known = approved()
    give_customer(known.case_id, customer("Inna firma (przykład)", BusinessLine.BUSINESS).pk)

    with pytest.raises(errors.OfferCustomerChangedError):
        clean(boss(), known.pk, 1)


def text_of(made: PrintedOffer) -> str:
    return made.content.read().decode()


def test_shop_assistant_without_the_right_to_offers_gets_nothing() -> None:
    known = approved()

    answer = Panel(seller(role=Role.TIME_ONLY)).ask("get", f"/{known.pk}/versions/1/draft-pdf")

    assert answer.status_code == 403


def test_text_of_a_real_pdf_says_what_is_sold_and_nothing_of_ours(engine: WeasyPrintPdf) -> None:
    """KA 1. The same words as in the HTML, and no cost, profit, supplier or note."""
    known = offer()
    costs = CostsData(purchase_net=pln("123.45"), supplier="Hurtownia Tajna", note="Rabat tajny")
    product = typed("Żółta łódź ćwiczebna", price="150.00", costs=costs)
    write(boss(), known, saying(product, terms="Płatność: 7 dni"))

    made = engine.render(printed(page_for_customer(known.versions.get()), is_draft=True))
    reader = PdfReader(BytesIO(made))
    text = " ".join(" ".join(page.extract_text() for page in reader.pages).split())

    fonts = [
        str(font.get_object()["/BaseFont"])
        for page in reader.pages
        for font in cast("Any", page)["/Resources"]["/Font"].values()
    ]
    assert fonts
    assert all("Geist" in name for name in fonts), fonts
    for expected in (known.number, "Żółta łódź ćwiczebna", "150,00", "184,50", "7 dni", "Projekt"):
        assert expected in text
    for secret in ("123,45", "26,55", "17,70", "21,51", "Hurtownia Tajna", "Rabat tajny"):
        assert secret not in text


def test_engine_opens_no_address_and_no_file(
    engine: WeasyPrintPdf, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    asked: list[str] = []
    monkeypatch.setattr("socket.socket.connect", lambda _, address: asked.append(str(address)))
    secret = tmp_path / "secret.css"
    secret.write_text('body::before { content: "WYCIEK" }', encoding="utf-8")
    addresses = ("http://127.0.0.1:9/x", "https://127.0.0.1:9/x", secret.as_uri())
    html = "".join(
        f"""
        <link rel="stylesheet" href="{one}"><link rel="attachment" href="{one}">
        <style>
          @import url("{one}");
          @font-face {{ font-family: Obcy; src: url("{one}") }}
          div {{ font-family: Obcy; background: url("{one}") }}
        </style>
        <img src="{one}"><object data="{one}"></object>
        <svg><image href="{one}"/><use href="{one}#x"/></svg><div>Zwykły tekst</div>
        """
        for one in addresses
    )

    made = engine.render(f"<body>{html}</body>")

    text = "".join(page.extract_text() for page in PdfReader(BytesIO(made)).pages)
    assert "Zwykły tekst" in text
    assert "WYCIEK" not in text
    assert b"EmbeddedFile" not in made
    assert asked == []
