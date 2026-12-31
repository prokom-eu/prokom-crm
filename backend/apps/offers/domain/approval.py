"""What the owner of the company says about a full offer (docs/07 §3, ADR 0016)."""

from enum import StrEnum


class Decision(StrEnum):
    APPROVED = "APPROVED"
    # Back to the team, with a note.
    RETURNED = "RETURNED"
    # Taken back by the team before anybody has decided.
    WITHDRAWN = "WITHDRAWN"
    # Somebody has sent the offer without waiting. Never an approval.
    BYPASSED = "BYPASSED"


class WithoutReason(StrEnum):
    """Why an offer has gone out without the owner of the company."""

    ON_THE_ROAD = "ON_THE_ROAD"
    NO_ANSWER = "NO_ANSWER"
    CUSTOMER_WAITS = "CUSTOMER_WAITS"
    BY_PHONE = "BY_PHONE"
    # Then in the words of whoever sends it.
    OTHER = "OTHER"


class Change(StrEnum):
    """What makes an approved offer another one. The internal note and the day of a cost do not."""

    LINES = "LINES"
    PRICES = "PRICES"
    DISCOUNT = "DISCOUNT"
    COSTS = "COSTS"
    VALIDITY = "VALIDITY"
    TERMS = "TERMS"
    # The layout, the texts, the blocks and the person who signs.
    PAGE = "PAGE"
    CUSTOMER = "CUSTOMER"


class WayOut(StrEnum):
    """Every way in which an offer reaches a customer."""

    SENDING = "SENDING"
    LINK = "LINK"
    # Without the word "Projekt" across the page.
    CLEAN_PDF = "CLEAN_PDF"
