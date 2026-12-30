from enum import StrEnum


class ProductSource(StrEnum):
    MANUAL = "MANUAL"
    IMPORT = "IMPORT"


class PriceSource(StrEnum):
    """Where we know the purchase price from."""

    INVOICE = "INVOICE"
    KSEF = "KSEF"
    PRICE_LIST = "PRICE_LIST"
    MANUAL = "MANUAL"
