from core.modules.registry import Module
from core.permissions.registry import Permission
from core.permissions.roles import Role
from core.permissions.switches import SwitchKind

# The menu gets its entry together with the screen.
MODULE = Module("catalog", "Katalog i Cennik usług", on_from_start=True)

CATALOG_VIEW = "catalog.view"
CATALOG_EDIT = "catalog.edit"
CATALOG_VIEW_COST = "catalog.view_cost"
CATALOG_SET_RATES = "catalog.set_rates"
PERMISSIONS = (
    Permission(CATALOG_VIEW, "Katalog i Cennik usług", {Role.SALES, Role.SHOP}),
    Permission(CATALOG_EDIT, "Dodawanie i zmiana produktów i zestawów", {Role.SALES}),
    # The same switch as for costs in offers, so one person has one switch.
    Permission(
        CATALOG_VIEW_COST,
        "Ceny zakupu i koszty usług",
        {Role.SALES},
        switch=SwitchKind.PURCHASE_PRICES,
    ),
    # Rates are the decision of the owner (docs/07 §2).
    Permission(CATALOG_SET_RATES, "Stawki Cennika usług", set()),
)
