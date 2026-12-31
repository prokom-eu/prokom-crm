from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from apps.cases.application.kinds import CaseKind
from apps.customers.application.work import NamedCustomer
from apps.today.domain.urgency import Situation
from core.domain.lines import BusinessLine


class ItemKind(StrEnum):
    CASE = "CASE"
    TASK = "TASK"
    PROMISE = "PROMISE"
    DRAFT = "DRAFT"


@dataclass(frozen=True, slots=True, kw_only=True)
class CaseOfItem:
    """The case itself, or the one that a task or a promise belongs to."""

    id: UUID
    number: str
    title: str = field(repr=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class Progress:
    """What a button needs to move a case further."""

    version: int
    line: BusinessLine
    kind: CaseKind
    stage_id: UUID
    is_answered: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class Thing:
    """Something to do for a customer or in the company. Never an amount (docs/06 §5)."""

    kind: ItemKind
    id: UUID
    title: str = field(repr=False)
    # What we do next, for a case.
    step: str = field(default="", repr=False)
    # Whose it is; None for a case that nobody has taken yet.
    person_id: UUID | None
    person_name: str = field(repr=False)
    customer: NamedCustomer | None = None
    has_hidden_customer: bool = False
    phone: str = field(default="", repr=False)
    # Whom exactly it was promised to, when that is known.
    contact_id: UUID | None = None
    case: CaseOfItem | None = None
    progress: Progress | None = None


@dataclass(frozen=True, slots=True)
class Item:
    thing: Thing
    situation: Situation
    until: datetime
    # Belongs to the strip "Wymaga reakcji".
    needs_reaction: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class DoneItem:
    kind: ItemKind
    id: UUID
    title: str = field(repr=False)
    case_id: UUID | None


@dataclass(frozen=True, slots=True, kw_only=True)
class LeftCase:
    """Its owner has left the company or may no longer see it."""

    case: CaseOfItem
    owner_name: str = field(repr=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class Reaction:
    """The strip that nobody can turn off: how many customers wait for too long."""

    answers: int
    promises: int
    drafts: int


@dataclass(frozen=True, slots=True, kw_only=True)
class Day:
    # The most urgent first.
    items: tuple[Item, ...]
    reaction: Reaction
    done: tuple[DoneItem, ...]
    # Only for the whole company.
    left_alone: tuple[LeftCase, ...]
    has_more: bool
