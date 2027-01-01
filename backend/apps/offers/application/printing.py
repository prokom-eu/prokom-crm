"""From an offer to its PDF. A version that went out has a file of its own, made only once."""

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from hashlib import sha256
from io import BytesIO
from typing import BinaryIO, cast
from uuid import UUID

from django.db import transaction

from apps.offers.application.errors import OfferTooLongToPrintError, PrintersBusyError
from apps.offers.application.leaving import require_ready_for_customer
from apps.offers.application.links import address_of
from apps.offers.application.page import CustomerPage, page_for_customer, page_for_staff
from apps.offers.application.ports import PdfRenderer
from apps.offers.application.printout import printed
from apps.offers.application.writing import require_complete
from apps.offers.domain.approval import WayOut
from apps.offers.models import Offer, OfferPdf, OfferVersion
from apps.offers.permissions import OFFERS_VIEW
from config.container import file_storage, pdf_renderer
from core.auth.models import StaffUser
from core.locks import try_lock_name
from core.permissions.application.access import require_permission
from core.permissions.application.records import RecordDeniedError, get_visible

# Printing for people who wait in front of the screen. More at once would take the whole server.
_PRINTERS = 2
_RETRY_AFTER_SECONDS = 5
# About a hundred sheets.
_MOST_ROWS = 5_000
_LETTERS_IN_A_ROW = 80


@dataclass(frozen=True, slots=True)
class PrintedOffer:
    number: str
    content: BinaryIO = field(repr=False)


def clean_pdf(user: StaffUser, offer_id: UUID, number: int, *, now: datetime) -> PrintedOffer:
    """What the customer gets, so only after the approval and only when it could also be sent.

    Whoever does not see the customer on the screen gets a page without them, never the kept file.
    """
    page, address, kept = _approved_page(user, offer_id, number, now)
    if kept:
        return PrintedOffer(page.number, file_storage().open(kept.sha256))
    return _made_now(page, is_draft=False, address=address)


def draft_pdf(user: StaffUser, offer_id: UUID, number: int) -> PrintedOffer:
    """For the team, with the word "Projekt" across every sheet."""
    return _made_now(page_for_staff(user, _version(user, offer_id, number)), is_draft=True)


def stored_pdf(version: OfferVersion) -> tuple[str, int]:
    """The key and the size. What is stored without a record nobody can reach."""
    content = _rendered(page_for_customer(version), is_draft=False, address=address_of(version))
    key = sha256(content).hexdigest()
    file_storage().save(key, [content])
    return key, len(content)


@transaction.atomic
def _approved_page(
    user: StaffUser, offer_id: UUID, number: int, now: datetime
) -> tuple[CustomerPage, str, OfferPdf | None]:
    """why a lock: a price saved between the question and the reading would go out unapproved."""
    version = _version(user, offer_id, number, is_locked=True)
    require_ready_for_customer(version, WayOut.CLEAN_PDF)
    if version.sent_at is None:
        require_complete(user, version.offer, version, now)
    page = page_for_staff(user, version)
    if page != page_for_customer(version):
        # The link would show the customer whom this person may not see.
        return page, "", None
    return page, address_of(version), OfferPdf.objects.filter(version=version).first()


def _version(
    user: StaffUser, offer_id: UUID, number: int, *, is_locked: bool = False
) -> OfferVersion:
    require_permission(user, OFFERS_VIEW)
    offers = Offer.objects.select_for_update() if is_locked else Offer.objects.all()
    offer = get_visible(user, offers, offer_id)
    version = offer.versions.select_related("offer", "issuer").filter(number=number).first()
    if version is None:
        raise RecordDeniedError
    return version


def _made_now(page: CustomerPage, *, is_draft: bool, address: str = "") -> PrintedOffer:
    with transaction.atomic():
        if not any(try_lock_name(f"offers.pdf:{one}") for one in range(_PRINTERS)):
            raise PrintersBusyError(retry_after=_RETRY_AFTER_SECONDS)
        return PrintedOffer(
            page.number, BytesIO(_rendered(page, is_draft=is_draft, address=address))
        )


def _rendered(page: CustomerPage, *, is_draft: bool, address: str) -> bytes:
    if sum(len(text) // _LETTERS_IN_A_ROW + text.count("\n") + 1 for text in _texts(page)) > (
        _MOST_ROWS
    ):
        raise OfferTooLongToPrintError
    return cast("PdfRenderer", pdf_renderer()).render(
        printed(page, is_draft=is_draft, address=address)
    )


def _texts(page: CustomerPage) -> Iterator[str]:
    yield from (page.intro, page.terms)
    for variant in page.variants:
        for line in variant.lines:
            yield line.name
            yield line.description
            yield from (f"{name} {value}" for name, value in line.parameters)
