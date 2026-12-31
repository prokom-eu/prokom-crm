from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from apps.capture.domain.draft import DraftState, Missing
from apps.customers.application.work import NamedCustomer


@dataclass(frozen=True, slots=True, kw_only=True)
class DraftData:
    """Nothing is required (docs/06 §4). Photos come after the draft, as its files."""

    text: str = field(default="", repr=False)
    phone: str = field(default="", repr=False)
    waits_today: bool = False
    # When it was written; None when just now. A change does not move it.
    captured_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class DraftFile:
    id: UUID
    name: str = field(repr=False)
    media_type: str


@dataclass(frozen=True, slots=True, kw_only=True)
class DraftRow:
    id: UUID
    version: int
    state: DraftState
    text: str = field(repr=False)
    phone: str = field(repr=False)
    waits_today: bool
    captured_at: datetime
    author_id: UUID
    author_name: str = field(repr=False)
    holder_id: UUID
    holder_name: str = field(repr=False)
    reason: str = field(repr=False)
    files: tuple[DraftFile, ...]
    missing: tuple[Missing, ...]
    # Guesses, which the screen marks "sprawdź". Nothing of it is saved with the draft.
    nips: tuple[str, ...] = field(repr=False)
    phones: tuple[str, ...] = field(repr=False)
    customers: tuple[NamedCustomer, ...]


@dataclass(frozen=True, slots=True)
class DraftPage:
    drafts: tuple[DraftRow, ...]
    has_more: bool
