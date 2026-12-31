"""What an offer is and where it stands (docs/07 §4)."""

from enum import StrEnum


class OfferKind(StrEnum):
    """A full one goes through the owner of the company, a quick one is made at the counter."""

    FULL = "FULL"
    QUICK = "QUICK"


class OfferState(StrEnum):
    """Of the newest version; the older ones are history."""

    DRAFT = "DRAFT"
    SENT = "SENT"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
