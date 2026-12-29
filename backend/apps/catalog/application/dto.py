from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from uuid import UUID

from apps.catalog.domain.kinds import PriceSource
from core.domain.lines import BusinessLine
from core.domain.money import Money


@dataclass(frozen=True, slots=True)
class Parameter:
    name: str
    value: str


@dataclass(frozen=True, slots=True, kw_only=True)
class ProductData:
    name: str
    vat_rate: str = "23"
    unit: str = "szt."
    ean: str = ""
    maker_symbol: str = ""
    brand: str = ""
    category: str = ""
    parameters: tuple[Parameter, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class ImportedProduct(ProductData):
    # The number of the product in the file.
    key: str


@dataclass(frozen=True, slots=True)
class ImportResult:
    added: int
    # Already in the catalog. Left as they are, because people may have corrected them.
    skipped: int
    # Added, but the EAN has a mistake.
    wrong_eans: int


@dataclass(frozen=True, slots=True, kw_only=True)
class PriceData:
    net: Money = field(repr=False)
    source: PriceSource
    valid_from: date
    valid_to: date | None = None
    supplier: str = field(default="", repr=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class ServiceData:
    name: str
    unit: str
    description: str = ""
    # None for every line.
    line: BusinessLine | None = None
    vat_rate: str = "23"


@dataclass(frozen=True, slots=True, kw_only=True)
class RateData:
    net: Money
    cost_net: Money = field(repr=False)
    minutes: int
    is_example: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class ItemData:
    """Exactly one of the two."""

    product_id: UUID | None = None
    service_id: UUID | None = None
    quantity: Decimal = Decimal(1)


@dataclass(frozen=True, slots=True)
class PriceOnDay:
    id: UUID
    net: Money = field(repr=False)
    supplier: str = field(repr=False)
    source: PriceSource
    valid_from: date
    valid_to: date | None


@dataclass(frozen=True, slots=True, kw_only=True)
class ProductCard(ProductData):
    id: UUID
    version: int
    ean_is_valid: bool
    # None for a person who may not see costs; empty when nobody knows the price.
    prices: tuple[PriceOnDay, ...] | None = field(repr=False)
    # The one that counts on the day of asking.
    current_price_id: UUID | None


@dataclass(frozen=True, slots=True, kw_only=True)
class ProductRow:
    id: UUID
    name: str
    brand: str
    maker_symbol: str
    ean: str
    ean_is_valid: bool
    category: str
    unit: str
    vat_rate: str


@dataclass(frozen=True, slots=True)
class ProductPage:
    rows: tuple[ProductRow, ...]
    has_more: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class ServiceOnDay:
    id: UUID
    version: int
    name: str
    description: str
    line: BusinessLine | None
    unit: str
    vat_rate: str
    net: Money
    # None for a person who may not see costs.
    cost_net: Money | None = field(repr=False)
    minutes: int
    is_example: bool
    valid_from: date


@dataclass(frozen=True, slots=True)
class BundleItemShown:
    product_id: UUID | None
    service_id: UUID | None
    name: str
    unit: str
    quantity: Decimal


@dataclass(frozen=True, slots=True)
class BundleShown:
    id: UUID
    version: int
    name: str
    items: tuple[BundleItemShown, ...]
