from enum import StrEnum


class BusinessLine(StrEnum):
    """Lines of the company (docs/02). They decide who sees a customer, a case and an offer."""

    BUSINESS = "BIZNES"
    INSTALLATIONS = "INSTALACJE"
    SOFTWARE = "SOFTWARE"
    SHOPS = "SKLEPY"
