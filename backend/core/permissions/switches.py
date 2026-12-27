from dataclasses import dataclass
from enum import StrEnum

from core.domain.errors import DomainError


class SwitchKind(StrEnum):
    """What can be turned on or off for one person (docs/05 §2)."""

    LINE = "LINE"
    MODULE = "MODULE"
    PURCHASE_PRICES = "PURCHASE_PRICES"
    EXPORT = "EXPORT"


# These switches name their object: which line, which module.
KINDS_WITH_TARGET = frozenset({SwitchKind.LINE, SwitchKind.MODULE})


class InvalidSwitchTargetError(DomainError, code="invalid_switch_target"):
    """A line or a module has to be named; the other switches have nothing to name."""


@dataclass(frozen=True, slots=True)
class Switch:
    kind: SwitchKind
    target: str = ""

    def __post_init__(self) -> None:
        if bool(self.target) != (self.kind in KINDS_WITH_TARGET):
            raise InvalidSwitchTargetError(kind=self.kind, target=self.target)
