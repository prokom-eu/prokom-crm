"""Modules of the system and their place in the menu. Every app registers its own (docs/05 §6)."""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from enum import Enum

_CODE = re.compile(r"[a-z][a-z_]*")
# why: the panel puts it in a link, so it must not lead to another page of the internet.
_PATH = re.compile(r"(/[a-z0-9-]+)+")


class InvalidModuleError(ValueError):
    pass


class DuplicateModuleError(ValueError):
    pass


class UnknownModuleError(LookupError):
    """A mistyped code. It is never treated as a module that is on."""


class Area(Enum):
    """Areas of the menu in the order in which people see them (docs/17 §4)."""

    TODAY = "Dziś"
    SALES = "Sprzedaż"
    SHOP = "Sklep"
    DELIVERY = "Realizacja"
    MONEY = "Pieniądze"
    TEAM = "Zespół"
    COMPANY = "Firma"


@dataclass(frozen=True, slots=True)
class MenuItem:
    label: str
    path: str
    area: Area
    permission: str

    def __post_init__(self) -> None:
        if not self.label or not _PATH.fullmatch(self.path):
            raise InvalidModuleError(self.label, self.path)


@dataclass(frozen=True, slots=True)
class Module:
    """`code` is the name of the package: views in `apps/offers/` belong to the module `offers`."""

    code: str
    name: str
    # Until somebody uses the switch.
    on_from_start: bool
    menu: tuple[MenuItem, ...] = ()
    # False for what the company cannot lose, e.g. the strip "Wymaga reakcji" (docs/05 §6).
    can_be_off: bool = True

    def __post_init__(self) -> None:
        is_off_for_good = not self.on_from_start and not self.can_be_off
        if not _CODE.fullmatch(self.code) or not self.name or is_off_for_good:
            raise InvalidModuleError(self.code)


class ModuleRegistry:
    def __init__(self) -> None:
        self._modules: dict[str, Module] = {}

    def register(self, module: Module) -> None:
        # why: Django may start an app twice (tests with other settings); the same entry is fine.
        if self._modules.get(module.code, module) != module:
            raise DuplicateModuleError(module.code)
        self._modules[module.code] = module

    def get(self, code: str) -> Module:
        try:
            return self._modules[code]
        except KeyError as error:
            raise UnknownModuleError(code) from error

    def __iter__(self) -> Iterator[Module]:
        return iter(self._modules.values())


modules = ModuleRegistry()
