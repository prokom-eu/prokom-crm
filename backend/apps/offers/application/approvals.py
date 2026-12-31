"""Steps shared by the actions that ask, decide and undo."""

from collections.abc import Sequence
from datetime import datetime

from apps.offers.application.deputies import is_deputy
from apps.offers.application.leaving import approvals_in_force
from apps.offers.application.writing import move, newest_version
from apps.offers.domain.approval import Change, Decision
from apps.offers.domain.states import OfferKind, OfferState, OfferStateError
from apps.offers.models import Approval, Offer, OfferVersion
from apps.offers.permissions import OFFERS_APPROVE
from core.auth.models import StaffUser
from core.calendar.business_calendar import company_day
from core.permissions.application.access import has_permission


def waiting_question(offer: Offer) -> Approval:
    """Of an offer that is with the owner now. A decision about any other one is too late."""
    if offer.state != OfferState.WAITING:
        raise OfferStateError(state=offer.state)
    return newest_version(offer).approvals.get(decision="")


def decide(
    question: Approval, decision: Decision, person: StaffUser, now: datetime, *, note: str = ""
) -> Approval:
    question.decision, question.note = decision, note
    question.decided_by, question.decided_at = person, now
    # The owner reads these after coming back. Sending without a decision is on a list of its own.
    is_decided = decision in {Decision.APPROVED, Decision.RETURNED}
    question.as_deputy = is_decided and is_deputy(person, company_day(now))
    question.save()
    return question


def agreed_how(offer: Offer, version: OfferVersion, person: StaffUser, now: datetime) -> str:
    """For the log: on what ground the offer goes out.

    An owner who sends agrees by it. A deputy does not: their decision has to be one of its own,
    because the owner reads it after coming back.
    """
    if offer.kind == OfferKind.QUICK:
        return "NOT_NEEDED"
    if approvals_in_force(version).exists():
        return "APPROVED"
    if not has_permission(person, OFFERS_APPROVE):
        return ""
    waiting = version.approvals.filter(decision="").first()
    question = waiting or Approval(version=version, asked_by=person, asked_at=now)
    decide(question, Decision.APPROVED, person, now)
    return "BY_SENDER"


def undo_approval(
    offer: Offer, version: OfferVersion, changed: Sequence[Change], person: StaffUser, now: datetime
) -> Approval | None:
    """A changed offer is no longer the one that the owner has read."""
    if offer.state != OfferState.APPROVED or not changed:
        return None
    undone = approvals_in_force(version).get()
    undone.undone_at, undone.undone_by, undone.changed = now, person, list(changed)
    undone.save()
    move(offer, OfferState.DRAFT)
    return undone
