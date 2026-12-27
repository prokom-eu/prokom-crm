from enum import StrEnum


class Role(StrEnum):
    """Starting sets of permissions (docs/05 §2). Switches of a person refine them."""

    OWNER = "OWNER"
    SALES = "SALES"
    SHOP = "SHOP"
    TIME_ONLY = "TIME_ONLY"
