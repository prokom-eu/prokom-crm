"""The only door through which an offer leaves the company (KA 1 of step 1.15, ADR 0016).

Marking as sent asks here today. The public link and the clean PDF of step 1.16 have to ask here
too; `tests/security/test_offer_leaving.py` knows all three.
"""

from django.db.models import QuerySet

from apps.offers.application.errors import OfferNotApprovedError
from apps.offers.domain.approval import Decision, WayOut
from apps.offers.domain.states import OfferKind
from apps.offers.models import Approval, OfferVersion, UnapprovedSend


def approvals_in_force(version: OfferVersion) -> QuerySet[Approval]:
    return version.approvals.filter(decision=Decision.APPROVED, undone_at=None)


def require_ready_for_customer(version: OfferVersion, way: WayOut) -> None:
    """Refuses unless somebody has agreed to exactly this version.

    The one exception leaves a record of its own: sent without the owner, with a reason.
    """
    if version.offer.kind == OfferKind.QUICK or approvals_in_force(version).exists():
        return
    if UnapprovedSend.objects.filter(version=version).exists():
        return
    raise OfferNotApprovedError(way=way)
