"""The printout as a PDF: on demand, and kept for every version that went out (docs/07 §5)."""

from datetime import timedelta

import pytest
import time_machine
from celery.exceptions import SoftTimeLimitExceeded
from django.db import ProgrammingError, transaction
from structlog.testing import capture_logs

from apps.offers.application.commands import keep_pdf
from apps.offers.application.errors import (
    OfferNotSentError,
    OfferPdfKeptError,
    OfferTooLongToPrintError,
    PdfEngineMissingError,
)
from apps.offers.application.links import address_of
from apps.offers.application.printing import clean_pdf, draft_pdf
from apps.offers.application.qr import qr_of
from apps.offers.models import Offer, OfferLine, OfferPdf
from apps.offers.permissions import OFFERS_EDIT
from apps.offers.tests.api import Panel
from apps.offers.tests.builders import approved, offer, saying, sent, typed, write
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW
from core.calendar.clock import FixedClock
from core.events.application.deliveries import deliver_due
from core.events.models import Event
from tests.company import boss
from tests.events import deliver_twice
from tests.fakes import FakePdf, MemoryStorage

pytestmark = pytest.mark.django_db


def prints() -> None:
    deliver_due(FixedClock(NOW + timedelta(minutes=1)))


def clean(known: Offer, user: StaffUser | None = None) -> str:
    return clean_pdf(user or boss(), known.pk, 1, now=NOW).content.read().decode()


def test_draft_says_that_it_is_one_and_a_clean_one_does_not() -> None:
    known = approved()

    assert "Projekt" in draft_pdf(boss(), known.pk, 1).content.read().decode()
    assert "Projekt" not in clean(known)


def test_sent_version_gets_its_file_once() -> None:
    known = sent()

    deliver_twice()

    kept = OfferPdf.objects.get(version__offer=known)
    assert kept.size == len(MemoryStorage().open(kept.sha256).read())
    event = Event.objects.get(type="offer.pdf.made")
    assert (event.automation, event.payload) == ("offers.print_sent", {"data": {"version": 1}})


def test_draft_gets_no_file() -> None:
    known = offer()
    write(boss(), known, saying(typed()))
    prints()
    ctx = Context.for_schedule("offers.pdf", granted={OFFERS_EDIT}, clock=FixedClock(NOW))

    for number in (1, 2):
        with pytest.raises(OfferNotSentError):
            keep_pdf(ctx, offer_id=known.pk, number=number)
    assert not OfferPdf.objects.exists()


def test_everybody_gets_the_kept_file_and_not_a_new_one(monkeypatch: pytest.MonkeyPatch) -> None:
    known = sent()
    before = clean(known)
    prints()
    StaffUser.objects.update(full_name="Ktoś Inny")

    monkeypatch.setattr(FakePdf, "fails_with", PdfEngineMissingError())

    assert clean(known) == before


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


def test_printout_that_fails_holds_nothing_back_and_is_tried_again(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    good, broken = sent(), sent()
    render = FakePdf.render

    def fails(self: FakePdf, html: str) -> bytes:
        if broken.number in html:
            # As when a printout takes too long.
            raise SoftTimeLimitExceeded
        return render(self, html)

    monkeypatch.setattr(FakePdf, "render", fails)
    with capture_logs() as logs:
        prints()

    assert OfferPdf.objects.get().version.offer_id == good.pk
    assert [one["subscriber"] for one in logs] == ["offers.print_sent"]
    monkeypatch.undo()
    deliver_due(FixedClock(NOW + timedelta(minutes=3)))
    assert OfferPdf.objects.filter(version__offer=broken).exists()


def test_offer_too_long_for_the_server_is_not_printed() -> None:
    known = approved()
    OfferLine.objects.filter(variant__version__offer=known).update(description="a\n" * 5000)

    with pytest.raises(OfferTooLongToPrintError):
        draft_pdf(boss(), known.pk, 1)


def test_browser_saves_the_file_and_never_runs_it() -> None:
    known = approved()

    with time_machine.travel(NOW, tick=False):
        answer = Panel(boss()).ask("get", f"/{known.pk}/versions/1/pdf")

    assert answer.status_code == 200
    assert answer["Content-Type"] == "application/pdf"
    assert answer["X-Content-Type-Options"] == "nosniff"
    assert "sandbox" in answer["Content-Security-Policy"]
    name = f"Oferta {known.number.replace('/', '-')}.pdf"
    assert answer["Content-Disposition"] == f'attachment; filename="{name}"'


def test_printout_carries_a_code_that_opens_the_offer() -> None:
    """In the kept file and in one made on demand, and never in a draft."""
    known = sent()
    code = qr_of(address_of(known.versions.get())).path
    assert code in clean(known)
    prints()

    assert code in clean(known)
    assert "<svg" not in draft_pdf(boss(), known.pk, 1).content.read().decode()
