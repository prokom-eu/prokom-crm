"""The printout of one version. Clean only after the approval; a draft says that it is one."""

from uuid import UUID

from django.http import FileResponse
from drf_spectacular.types import OpenApiTypes
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.offers.application.printing import PrintedOffer, clean_pdf, draft_pdf
from apps.offers.permissions import OFFERS_VIEW
from core.api.middleware import CONTENT_SECURITY_POLICY
from core.auth.api.base import clock, documented, own_account
from core.permissions.api.permissions import RequirePermission

_PDF = {(200, "application/pdf"): OpenApiTypes.BINARY}


class OfferPdfView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_VIEW

    @documented("offer_pdf", _PDF, problems=(401, 403, 404, 409, 429, 503))
    def get(self, request: Request, pk: UUID, number: int) -> FileResponse:
        return _file(clean_pdf(own_account(request), pk, number, now=clock.now()), "Oferta")


class OfferDraftPdfView(APIView):
    permission_classes = (RequirePermission,)
    required_permission = OFFERS_VIEW

    @documented("offer_draft_pdf", _PDF, problems=(401, 403, 404, 409, 429, 503))
    def get(self, request: Request, pk: UUID, number: int) -> FileResponse:
        return _file(draft_pdf(own_account(request), pk, number), "Projekt oferty")


def _file(made: PrintedOffer, name: str) -> FileResponse:
    """Always as an attachment, as in `core/files/api/views.py`."""
    response = FileResponse(
        made.content,
        as_attachment=True,
        # A slash in a name would be a folder.
        filename=f"{name} {made.number.replace('/', '-')}.pdf",
        content_type="application/pdf",
    )
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = f"{CONTENT_SECURITY_POLICY}; sandbox"
    return response
