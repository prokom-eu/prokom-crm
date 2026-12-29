from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from apps.customers.domain.cards import (
    AddressKind,
    ConsentChannel,
    ConsentPurpose,
    ConsentSource,
    CustomerKind,
    CustomerSource,
    CustomerState,
    DuplicateReason,
)
from core.domain.lines import BusinessLine
from core.events.application.queries import TimelineEntry


@dataclass(frozen=True, slots=True, kw_only=True)
class CardData:
    """What people write on the card. The owner, the people and the addresses change separately."""

    kind: CustomerKind
    name: str = field(repr=False)
    lines: tuple[BusinessLine, ...]
    source: CustomerSource = CustomerSource.UNKNOWN
    short_name: str = field(default="", repr=False)
    nip: str = field(default="", repr=False)
    regon: str = field(default="", repr=False)
    how_to_talk: str = field(default="", repr=False)
    referred_by: UUID | None = None
    payer: UUID | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class PersonData:
    first_name: str = field(default="", repr=False)
    last_name: str = field(default="", repr=False)
    role: str = field(default="", repr=False)
    phone: str = field(default="", repr=False)
    email: str = field(default="", repr=False)
    is_main: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class AddressData:
    kind: AddressKind
    city: str = field(repr=False)
    street: str = field(default="", repr=False)
    postal_code: str = field(default="", repr=False)


@dataclass(frozen=True, slots=True)
class CustomerName:
    id: UUID
    name: str = field(repr=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class ConsentData:
    channel: ConsentChannel
    purpose: ConsentPurpose
    source: ConsentSource
    text_version: str
    given_at: datetime
    # The phone or the e-mail that the person said yes to; empty for the portal.
    given_for: str = field(default="", repr=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class ConsentOnCard(ConsentData):
    id: UUID
    # The phone or the e-mail that it is for; empty for the portal.
    given_for: str = field(repr=False)
    withdrawn_at: datetime | None
    ended_by_new_address: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class PersonOnCard(PersonData):
    id: UUID
    # Also those taken back, the newest first.
    consents: tuple[ConsentOnCard, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class AddressOnCard(AddressData):
    id: UUID


@dataclass(frozen=True, slots=True)
class UndoableMerge:
    id: UUID
    source: CustomerName


@dataclass(frozen=True, slots=True, kw_only=True)
class CustomerCard:
    # Another one than asked for when the card has been merged: this is the redirect.
    id: UUID
    version: int
    state: CustomerState
    kind: CustomerKind
    name: str = field(repr=False)
    short_name: str = field(repr=False)
    nip: str = field(repr=False)
    regon: str = field(repr=False)
    lines: tuple[BusinessLine, ...]
    source: CustomerSource
    how_to_talk: str = field(repr=False)
    owner_id: UUID
    owner_name: str
    # None also when the card exists but this person may not see it.
    referred_by: CustomerName | None
    payer: CustomerName | None
    people: tuple[PersonOnCard, ...]
    addresses: tuple[AddressOnCard, ...]
    # The last merge into this card, as long as it can still be undone.
    undoable_merge: UndoableMerge | None


@dataclass(frozen=True, slots=True, kw_only=True)
class CustomerFilters:
    text: str = field(default="", repr=False)
    kind: CustomerKind | None = None
    line: BusinessLine | None = None
    owner_id: UUID | None = None
    state: CustomerState = CustomerState.ACTIVE


@dataclass(frozen=True, slots=True, kw_only=True)
class CustomerRow:
    id: UUID
    name: str = field(repr=False)
    kind: CustomerKind
    city: str = field(repr=False)
    lines: tuple[BusinessLine, ...]
    owner_name: str


@dataclass(frozen=True, slots=True)
class CustomerPage:
    rows: tuple[CustomerRow, ...]
    has_more: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class DuplicatePair:
    id: UUID
    reasons: tuple[DuplicateReason, ...]
    first: CustomerName
    second: CustomerName


@dataclass(frozen=True, slots=True)
class DuplicatePage:
    pairs: tuple[DuplicatePair, ...]
    has_more: bool


@dataclass(frozen=True, slots=True)
class History:
    events: tuple[TimelineEntry, ...]
    has_more: bool


@dataclass(frozen=True, slots=True)
class PossibleOwner:
    id: UUID
    name: str
    lines: tuple[BusinessLine, ...]
