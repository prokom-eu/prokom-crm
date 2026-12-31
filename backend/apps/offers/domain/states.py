"""What an offer is and where it stands (docs/07 §4)."""

from enum import StrEnum

from core.domain.errors import DomainError


class OfferKind(StrEnum):
    """A full one goes through the owner of the company, a quick one is made at the counter."""

    FULL = "FULL"
    QUICK = "QUICK"


class OfferState(StrEnum):
    """Of the newest version; the older ones are history."""

    DRAFT = "DRAFT"
    # With the owner of the company; the team does not write in it.
    WAITING = "WAITING"
    APPROVED = "APPROVED"
    SENT = "SENT"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


_NEXT = {
    # Straight to the customer: a quick one, or one that an approver sends.
    OfferState.DRAFT: {OfferState.WAITING, OfferState.SENT},
    OfferState.WAITING: {OfferState.DRAFT, OfferState.APPROVED, OfferState.SENT},
    # A change after the approval takes it back to a draft.
    OfferState.APPROVED: {OfferState.DRAFT, OfferState.SENT},
    OfferState.SENT: {
        OfferState.ACCEPTED,
        OfferState.REJECTED,
        OfferState.EXPIRED,
        # A new version, also after a refusal: the customer may still change their mind.
        OfferState.DRAFT,
    },
    OfferState.REJECTED: {OfferState.DRAFT},
    OfferState.EXPIRED: {OfferState.DRAFT},
    OfferState.ACCEPTED: set(),
}


class OfferStateError(DomainError, code="offer_state"):
    """From where the offer stands, this cannot happen."""


def require_move(start: OfferState, end: OfferState) -> None:
    if end not in _NEXT[start]:
        raise OfferStateError(state=start)
