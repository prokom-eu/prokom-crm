from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from apps.cases.domain.progress import CaseKind, CaseSource, CaseState, GateRule, Outcome
from apps.customers.application.work import NamedCustomer
from core.domain.lines import BusinessLine
from core.domain.money import Money


@dataclass(frozen=True, slots=True, kw_only=True)
class CaseData:
    """What people write about a case. The owner, the stage and the next step change separately."""

    title: str = field(repr=False)
    description: str = field(default="", repr=False)
    customer_id: UUID | None = None
    estimated: Money | None = field(default=None, repr=False)
    source: CaseSource = CaseSource.UNKNOWN
    # The person said nothing about the customer, which is not the same as "nobody".
    keeps_customer: bool = False


@dataclass(frozen=True, slots=True)
class NextStep:
    """What we do next and until when."""

    text: str = field(repr=False)
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class CaseFilters:
    state: CaseState = CaseState.OPEN
    line: BusinessLine | None = None
    kind: CaseKind | None = None
    owner_id: UUID | None = None
    # New ones that nobody has taken.
    only_to_take: bool = False
    customer_id: UUID | None = None
    text: str = field(default="", repr=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class CaseRow:
    id: UUID
    version: int
    number: str
    title: str = field(repr=False)
    line: BusinessLine
    kind: CaseKind
    stage_id: UUID
    state: CaseState
    # None also when this person may not see the customer.
    customer: NamedCustomer | None
    owner_id: UUID | None
    owner_name: str = field(repr=False)
    next_step: str = field(repr=False)
    next_step_at: datetime | None
    answer_by: datetime
    answered_at: datetime | None
    estimated_net: Decimal | None = field(repr=False)


@dataclass(frozen=True, slots=True)
class CasePage:
    rows: tuple[CaseRow, ...]
    has_more: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class CaseCard:
    row: CaseRow
    description: str = field(repr=False)
    source: CaseSource
    confirmed: tuple[GateRule, ...]
    # Without its name, because the person may not see the card.
    has_hidden_customer: bool
    reported_at: datetime
    closed_at: datetime | None
    reason: str
    why: str = field(repr=False)
    may_give: bool


@dataclass(frozen=True, slots=True)
class GateOnScreen:
    rule: GateRule
    message: str
    # False: the system checks it, so the person cannot say it.
    is_confirmed_by_person: bool


@dataclass(frozen=True, slots=True)
class StageOnScreen:
    id: UUID
    name: str
    is_final: bool
    gates: tuple[GateOnScreen, ...]


@dataclass(frozen=True, slots=True)
class Process:
    line: BusinessLine
    kind: CaseKind
    name: str
    stages: tuple[StageOnScreen, ...]


@dataclass(frozen=True, slots=True)
class Reason:
    id: UUID
    outcome: Outcome
    name: str
