"""From an offer to its PDF. A version that went out has a file of its own, made only once."""

from dataclasses import dataclass, field
from hashlib import sha256
from io import BytesIO
from typing import BinaryIO, cast
from uuid import UUID

from apps.offers.application.leaving import require_ready_for_customer
from apps.offers.application.page import CustomerPage, page_for_customer, page_for_staff
from apps.offers.application.ports import PdfRenderer
from apps.offers.application.printout import printed
from apps.offers.domain.approval import WayOut
from apps.offers.models import Offer, OfferPdf, OfferVersion
from apps.offers.permissions import OFFERS_VIEW
from config.container import file_storage, pdf_renderer
from core.auth.models import StaffUser
from core.permissions.application.access import require_permission
from core.permissions.application.records import RecordDeniedError, get_visible


@dataclass(frozen=True, slots=True)
class PrintedOffer:
    number: str
    content: BinaryIO = field(repr=False)


def clean_pdf(user: StaffUser, offer_id: UUID, number: int) -> PrintedOffer:
    """What the customer gets, so only after the approval.

    Whoever does not see the customer on the screen gets a page without them, never the kept file.
    """
    version = _version(user, offer_id, number)
    require_ready_for_customer(version, WayOut.CLEAN_PDF)
    kept = OfferPdf.objects.filter(version=version).first()
    page = page_for_staff(user, version)
    if kept and page == page_for_customer(version):
        return PrintedOffer(page.number, file_storage().open(kept.sha256))
    return _made_now(page, is_draft=False)


def draft_pdf(user: StaffUser, offer_id: UUID, number: int) -> PrintedOffer:
    """For the team, with the word "Projekt" across every sheet."""
    return _made_now(page_for_staff(user, _version(user, offer_id, number)), is_draft=True)


def stored_pdf(version: OfferVersion) -> tuple[str, int]:
    """The key and the size. What is stored without a record nobody can reach."""
    content = _rendered(page_for_customer(version), is_draft=False)
    key = sha256(content).hexdigest()
    file_storage().save(key, [content])
    return key, len(content)


def _version(user: StaffUser, offer_id: UUID, number: int) -> OfferVersion:
    require_permission(user, OFFERS_VIEW)
    offer = get_visible(user, Offer.objects.all(), offer_id)
    version = offer.versions.select_related("offer", "issuer").filter(number=number).first()
    if version is None:
        raise RecordDeniedError
    return version


def _made_now(page: CustomerPage, *, is_draft: bool) -> PrintedOffer:
    return PrintedOffer(page.number, BytesIO(_rendered(page, is_draft=is_draft)))


def _rendered(page: CustomerPage, *, is_draft: bool) -> bytes:
    return cast("PdfRenderer", pdf_renderer()).render(printed(page, is_draft=is_draft))
