from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from apps.cases.application.work import NamedCase
from apps.customers.application.work import NamedCustomer
from apps.offers.domain.content import Block, Layout, LineKind
from apps.offers.domain.pricing import Basis, LineWarning
from apps.offers.domain.states import OfferKind, OfferState
from core.domain.lines import BusinessLine
from core.domain.money import Money


@dataclass(frozen=True, slots=True, kw_only=True)
class OfferFilters:
    state: OfferState | None = None
    kind: OfferKind | None = None
    line: BusinessLine | None = None
    case_id: UUID | None = None
    # A part of the number.
    text: str = field(default="", repr=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class CostsData:
    """What a person with the right to costs writes at a line."""

    purchase_net: Money | None = field(default=None, repr=False)
    supplier: str = field(default="", repr=False)
    valid_to: date | None = None
    note: str = field(default="", repr=False)
    # Somebody has just asked about the price, also when it is still the same.
    is_checked: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class LineData:
    kind: LineKind
    # A line that the offer already has. A new one may name a thing from the catalog instead: its
    # empty name, unit and VAT rate, and the price of a service, are then copied from there.
    id: UUID | None = None
    catalog_id: UUID | None = None
    name: str = ""
    description: str = ""
    unit: str = ""
    vat_rate: str = ""
    quantity: Decimal = Decimal(1)
    unit_price: Money | None = None
    entered_as: Basis = Basis.NET
    discount_percent: Decimal = Decimal(0)
    # None: the person says nothing about costs, so they stay as they are.
    costs: CostsData | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class VariantData:
    name: str = ""
    lines: tuple[LineData, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class VersionData:
    """Everything that the offer says, also what stays the same."""

    layout: Layout
    basis: Basis
    issuer_id: UUID
    valid_until: date
    blocks: frozenset[Block] = frozenset(Block)
    intro: str = field(default="", repr=False)
    terms: str = field(default="", repr=False)
    variants: tuple[VariantData, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class ProfitShown:
    # All three are empty when no line has a known cost: unknown is not zero.
    profit: Decimal | None = field(repr=False)
    margin_percent: Decimal | None = field(repr=False)
    markup_percent: Decimal | None = field(repr=False)
    sale_net: Decimal | None = field(repr=False)
    cost_net: Decimal | None = field(repr=False)
    unknown_lines: int = field(repr=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class CostsShown:
    purchase_net: Decimal | None = field(repr=False)
    since: date | None
    valid_to: date | None
    source: str = field(repr=False)
    supplier: str = field(repr=False)
    note: str = field(repr=False)
    warnings: tuple[LineWarning, ...] = field(repr=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class LineShown:
    # None in a preview, for a line that is not saved yet.
    id: UUID | None
    kind: LineKind
    catalog_id: UUID | None
    name: str
    description: str
    parameters: tuple[tuple[str, str], ...]
    unit: str
    vat_rate: str
    # The amounts are empty for a text.
    quantity: Decimal | None
    unit_price: Decimal | None
    entered_as: Basis | None
    discount_percent: Decimal
    unit_net: Decimal | None
    unit_gross: Decimal | None
    value: Decimal | None
    # None for a person who may not see costs.
    costs: CostsShown | None = field(repr=False)


@dataclass(frozen=True, slots=True)
class RateShown:
    vat_rate: str
    net: Decimal
    vat: Decimal
    gross: Decimal


@dataclass(frozen=True, slots=True, kw_only=True)
class VariantShown:
    # None in a preview.
    id: UUID | None
    name: str
    lines: tuple[LineShown, ...]
    net: Decimal
    vat: Decimal
    gross: Decimal
    by_rate: tuple[RateShown, ...]
    # None for a person who may not see costs.
    profit: ProfitShown | None = field(repr=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class VersionShown:
    number: int
    layout: Layout
    basis: Basis
    issuer_id: UUID
    issuer_name: str = field(repr=False)
    valid_until: date
    blocks: tuple[Block, ...]
    intro: str = field(repr=False)
    terms: str = field(repr=False)
    # Of a sent version, whoever got it. None also when this person may not see them.
    customer: NamedCustomer | None
    # None for a draft.
    sent_at: datetime | None
    sent_by_name: str | None = field(repr=False)
    variants: tuple[VariantShown, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class OfferRow:
    id: UUID
    version: int
    number: str
    kind: OfferKind
    line: BusinessLine
    state: OfferState
    # None also when this person may not see it.
    case: NamedCase | None
    customer: NamedCustomer | None
    issuer_id: UUID
    issuer_name: str = field(repr=False)
    # Of the newest version, so None while somebody writes it.
    sent_by_name: str | None = field(repr=False)
    basis: Basis
    # Empty for a comparison, which has no common sum.
    net: Decimal | None
    gross: Decimal | None
    # None for a comparison and for a person who may not see costs.
    profit: ProfitShown | None = field(repr=False)
    # The newest one: 2 means that the offer has already been corrected once.
    version_number: int
    valid_until: date
    created_at: datetime


@dataclass(frozen=True, slots=True)
class OfferPage:
    rows: tuple[OfferRow, ...]
    has_more: bool


@dataclass(frozen=True, slots=True)
class OfferCard:
    row: OfferRow
    content: VersionShown
    accepted_variant_id: UUID | None
    # What the customer said when they last refused, also when a new version is being written.
    rejected_because: str = field(repr=False)
    # The case has another customer than the offer, so somebody has to decide whose it is.
    customer_changed: bool
