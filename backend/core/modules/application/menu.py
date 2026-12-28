"""The menu of one person. What is missing here does not exist for them (docs/17 §4)."""

from collections.abc import Iterator
from dataclasses import dataclass

from core.auth.models import StaffUser
from core.modules.application.queries import modules_on
from core.modules.registry import Area, MenuItem, modules
from core.permissions.application.access import permissions_of


@dataclass(frozen=True, slots=True)
class MenuArea:
    area: Area
    # Code of the module and its item.
    items: list[tuple[str, MenuItem]]


def menu_of(user: StaffUser) -> list[MenuArea]:
    visible = list(_items_for(user))
    areas = [
        MenuArea(area, [(module, item) for module, item in visible if item.area is area])
        for area in Area
    ]
    return [area for area in areas if area.items]


def _items_for(user: StaffUser) -> Iterator[tuple[str, MenuItem]]:
    turned_on, rights = modules_on(user), permissions_of(user)
    for module in modules:
        if module.code in turned_on:
            yield from ((module.code, item) for item in module.menu if item.permission in rights)
