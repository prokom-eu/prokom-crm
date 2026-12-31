from core.domain.errors import DomainError


class OfferCaseClosedError(DomainError, code="offer_case_closed"):
    """Nobody prepares an offer in a case that is over."""
