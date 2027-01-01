"""The printout as a PDF: on demand, and kept for every version that went out (docs/07 §5)."""

from datetime import timedelta

import pytest
from django.db import ProgrammingError, transaction
from structlog.testing import capture_logs

from apps.offers.application.commands import keep_pdf
from apps.offers.application.errors import OfferPdfKeptError, PdfEngineMissingError
from apps.offers.application.printing import clean_pdf, draft_pdf
from apps.offers.application.schedule import print_sent
from apps.offers.models import OfferPdf
from apps.offers.permissions import OFFERS_EDIT
from apps.offers.tasks import print_sent_offers
from apps.offers.tests.api import Panel
from apps.offers.tests.builders import approved, offer, saying, sent, typed, write
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW
from core.calendar.clock import FixedClock
from core.events.models import Event
from tests.company import boss
from tests.fakes import FakePdf, MemoryStorage

pytestmark = pytest.mark.django_db


def prints() -> None:
    clock = FixedClock(NOW + timedelta(minutes=1))
    print_sent(Context.for_schedule("offers.pdf", granted={OFFERS_EDIT}, clock=clock))


def test_draft_says_that_it_is_one_and_a_clean_one_does_not() -> None:
    known = approved()

    assert "Projekt" in draft_pdf(boss(), known.pk, 1).content.read().decode()
    assert "Projekt" not in clean_pdf(boss(), known.pk, 1).content.read().decode()


def test_sent_version_gets_its_file_once() -> None:
    known = sent()

    print_sent_offers()
    prints()

    kept = OfferPdf.objects.get(version__offer=known)
    assert kept.size == len(MemoryStorage().open(kept.sha256).read())
    event = Event.objects.get(type="offer.pdf.made")
    assert (event.automation, event.payload) == ("offers.pdf", {"data": {"version": 1}})


def test_draft_gets_no_file() -> None:
    write(boss(), offer(), saying(typed()))

    prints()

    assert not OfferPdf.objects.exists()


def test_everybody_gets_the_kept_file_and_not_a_new_one() -> None:
    known = sent()
    before = clean_pdf(boss(), known.pk, 1).content.read()
    prints()
    StaffUser.objects.update(full_name="Ktoś Inny")

    FakePdf.fails_with = PdfEngineMissingError()
    try:
        assert clean_pdf(boss(), known.pk, 1).content.read() == before
    finally:
        FakePdf.fails_with = None


def test_file_is_kept_once_and_the_database_refuses_to_change_it() -> None:
    known = sent()
    prints()
    kept = OfferPdf.objects.get()
    ctx = Context.for_schedule("offers.pdf", granted={OFFERS_EDIT}, clock=FixedClock(NOW))

    with pytest.raises(OfferPdfKeptError):
        keep_pdf(ctx, offer_id=known.pk, number=1)
    for change in (lambda: OfferPdf.objects.update(size=1), kept.delete):
        with pytest.raises(ProgrammingError), transaction.atomic():
            change()


def test_one_broken_offer_does_not_stop_the_others(monkeypatch: pytest.MonkeyPatch) -> None:
    broken, good = sent(), sent()
    render = FakePdf.render

    def fails(self: FakePdf, html: str) -> bytes:
        if broken.number in html:
            raise RuntimeError
        return render(self, html)

    monkeypatch.setattr(FakePdf, "render", fails)
    with capture_logs() as logs:
        prints()

    assert OfferPdf.objects.get().version.offer_id == good.pk
    assert [(one["event"], one["error"]) for one in logs] == [("offer_pdf_failed", "RuntimeError")]


def test_computer_without_the_engine_says_so_once(monkeypatch: pytest.MonkeyPatch) -> None:
    sent(), sent()
    monkeypatch.setattr(FakePdf, "fails_with", PdfEngineMissingError())

    with capture_logs() as logs:
        prints()

    assert [one["event"] for one in logs] == ["pdf_engine_missing"]


def test_browser_saves_the_file_and_never_runs_it() -> None:
    known = approved()

    answer = Panel(boss()).ask("get", f"/{known.pk}/versions/1/pdf")

    assert answer.status_code == 200
    assert answer["Content-Type"] == "application/pdf"
    assert answer["X-Content-Type-Options"] == "nosniff"
    assert "sandbox" in answer["Content-Security-Policy"]
    name = f"Oferta {known.number.replace('/', '-')}.pdf"
    assert answer["Content-Disposition"] == f'attachment; filename="{name}"'
