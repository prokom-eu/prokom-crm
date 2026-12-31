"""What an offer is built of (docs/07 §4)."""

from enum import StrEnum

from core.domain.errors import DomainError

MOST_VARIANTS = 3


class Layout(StrEnum):
    """One set with its sum, or variants next to each other, each with a sum of its own."""

    SET = "SET"
    COMPARISON = "COMPARISON"


class LineKind(StrEnum):
    PRODUCT = "PRODUCT"
    SERVICE = "SERVICE"
    # Only words, without a price.
    TEXT = "TEXT"


class Block(StrEnum):
    """Parts of the page that can be turned off. The lines are always there."""

    # Turned on only by a person: a repair or an extension would do instead.
    CHEAPER_WAY = "CHEAPER_WAY"

    INTRO = "INTRO"
    SUMMARY = "SUMMARY"
    TERMS = "TERMS"
    HOW_TO_ORDER = "HOW_TO_ORDER"
    CUSTOMER = "CUSTOMER"
    CONTACT = "CONTACT"


def every_block() -> list[str]:
    """What a new version starts with. A migration calls it, so it keeps its name and place."""
    return [one.value for one in Block if one is not Block.CHEAPER_WAY]


class OfferVariantsError(DomainError, code="offer_variants"):
    """A set is one variant; a comparison has up to three."""


def require_variants_fit(layout: Layout, count: int) -> None:
    most = 1 if layout is Layout.SET else MOST_VARIANTS
    if not 1 <= count <= most:
        raise OfferVariantsError(most=most)
