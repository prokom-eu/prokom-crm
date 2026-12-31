from core.domain.errors import DomainError


class OfferCaseClosedError(DomainError, code="offer_case_closed"):
    """Nobody prepares an offer in a case that is over."""


class OfferChangedError(DomainError, code="offer_changed"):
    """Somebody has saved it in the meantime."""


class OfferFrozenError(DomainError, code="offer_frozen"):
    """The customer has this version, so a change needs a new one."""


class OfferTextTooLongError(DomainError, code="offer_text_too_long"):
    pass


class OfferValidTooLongError(DomainError, code="offer_valid_too_long"):
    """Nobody promises a price for longer than a year."""


class OfferIssuerError(DomainError, code="offer_issuer"):
    """This person does not prepare offers of this line."""


class OfferLineUnknownError(DomainError, code="offer_line_unknown"):
    """This version has no such line, or it came twice."""


class OfferLineNameMissingError(DomainError, code="offer_line_name_missing"):
    pass


class OfferLinePriceMissingError(DomainError, code="offer_line_price_missing"):
    pass


class OfferCurrencyError(DomainError, code="offer_currency"):
    """Offers are in zlotys."""


class CatalogItemMissingError(DomainError, code="offer_catalog_item_missing"):
    """The catalog has no such product, or the price list of this line no such service."""
