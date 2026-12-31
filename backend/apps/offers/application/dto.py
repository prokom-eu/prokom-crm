from dataclasses import dataclass, field
from datetime import date, datetime
from uuid import UUID

from apps.cases.application.work import NamedCase
from apps.customers.application.work import NamedCustomer
from apps.offers.domain.pricing import Basis
from apps.offers.domain.states import OfferKind, OfferState
from core.domain.lines import BusinessLine


@dataclass(frozen=True, slots=True, kw_only=True)
class OfferFilters:
    state: OfferState | None = None
    kind: OfferKind | None = None
    line: BusinessLine | None = None
    case_id: UUID | None = None
    # A part of the number.
    text: str = field(default="", repr=False)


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
    basis: Basis
    # The newest one: 2 means that the offer has already been corrected once.
    version_number: int
    valid_until: date
    created_at: datetime


@dataclass(frozen=True, slots=True)
class OfferPage:
    rows: tuple[OfferRow, ...]
    has_more: bool
