"""Which way a case goes and what it needs to go further (docs/06 §2)."""

from collections.abc import Collection, Iterable, Set
from dataclasses import dataclass
from enum import StrEnum


class CaseKind(StrEnum):
    SALE = "SALE"
    REQUEST = "REQUEST"
    TENDER = "TENDER"
    COMPLAINT = "COMPLAINT"


class CaseState(StrEnum):
    OPEN = "OPEN"
    WON = "WON"
    LOST = "LOST"
    CANCELLED = "CANCELLED"


class Outcome(StrEnum):
    """How a case may end."""

    WON = "WON"
    LOST = "LOST"
    CANCELLED = "CANCELLED"


class CaseSource(StrEnum):
    """Where the customer wrote or came."""

    PHONE = "PHONE"
    EMAIL = "EMAIL"
    SHOP = "SHOP"
    VISIT = "VISIT"
    WEBSITE = "WEBSITE"
    UNKNOWN = "UNKNOWN"


class GateRule(StrEnum):
    """What a stage may ask for. Which stage asks for what is data."""

    HAS_NIP = "HAS_NIP"
    HAS_NEED = "HAS_NEED"
    HAS_SITE_PHOTOS = "HAS_SITE_PHOTOS"
    HAS_SITE_NOTE = "HAS_SITE_NOTE"
    HAS_WRITTEN_SCOPE = "HAS_WRITTEN_SCOPE"
    HAS_ACCEPTED_OFFER = "HAS_ACCEPTED_OFFER"
    HAS_DEPOSIT = "HAS_DEPOSIT"
    HAS_AGREED_DATE = "HAS_AGREED_DATE"
    HAS_SIGNED_PROTOCOL = "HAS_SIGNED_PROTOCOL"


# The system sees these itself. A person says the others, until what they are about lives here.
SEEN_BY_SYSTEM = frozenset({GateRule.HAS_NIP, GateRule.HAS_NEED})


@dataclass(frozen=True, slots=True)
class Gate:
    rule: GateRule
    # For the person, e.g. "Dodaj NIP klienta".
    message: str


@dataclass(frozen=True, slots=True)
class Step:
    """One stage with what it asks for."""

    position: int
    gates: tuple[Gate, ...] = ()


def missing_on_the_way(
    steps: Iterable[Step], *, start: int, end: int, met: Collection[GateRule]
) -> tuple[Gate, ...]:
    """Gates of every stage passed on the way, so a jump asks for no less. Going back is free."""
    passed = sorted(
        (step for step in steps if start < step.position <= end), key=lambda step: step.position
    )
    missing: dict[GateRule, Gate] = {}
    for step in passed:
        for gate in step.gates:
            if gate.rule not in met:
                missing.setdefault(gate.rule, gate)
    return tuple(missing.values())


def confirmable(said: Set[GateRule]) -> frozenset[GateRule]:
    """What a person may say on their own: not what the system would see."""
    return frozenset(said - SEEN_BY_SYSTEM)
