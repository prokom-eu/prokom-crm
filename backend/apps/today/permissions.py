from core.modules.registry import Area, MenuItem, Module
from core.permissions.registry import Permission
from core.permissions.roles import Role

TODAY_VIEW = "today.view"
# why: no roles, so only the owner of the system: here is the work of everybody.
TODAY_OVERSEE = "today.oversee"

MODULE = Module(
    "today",
    "Dziś",
    menu=(MenuItem("Dziś", "/dzis", Area.TODAY, TODAY_VIEW),),
    on_from_start=True,
    # why: the strip "Wymaga reakcji" is here, and the company cannot lose it.
    can_be_off=False,
)
PERMISSIONS = (
    Permission(TODAY_VIEW, "Ekran Dziś", {Role.SALES}),
    Permission(TODAY_OVERSEE, "Ekran Dziś innej osoby i całej firmy", frozenset()),
)
