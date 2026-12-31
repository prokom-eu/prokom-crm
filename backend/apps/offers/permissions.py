from typing import Any

from django.db.models import Model, QuerySet

from apps.offers.models import Offer
from core.auth.models import StaffUser
from core.modules.registry import Module
from core.permissions.application.access import lines_switched_on
from core.permissions.application.records import RecordRule
from core.permissions.registry import Permission
from core.permissions.roles import Role
from core.permissions.switches import SwitchKind

OFFERS_VIEW = "offers.view"
OFFERS_EDIT = "offers.edit"
OFFERS_VIEW_COST = "offers.view_cost"
OFFERS_SEND = "offers.send"
OFFERS_APPROVE = "offers.approve"
OFFERS_SEND_UNAPPROVED = "offers.send_unapproved"
# The screen comes in step 1.17, and a place in the menu with it.
MODULE = Module("offers", "Oferty", on_from_start=True)
PERMISSIONS = (
    Permission(OFFERS_VIEW, "Oferty", {Role.SALES}),
    Permission(OFFERS_EDIT, "Przygotowanie ofert", {Role.SALES}),
    Permission(OFFERS_SEND, "Wysłanie oferty", {Role.SALES}),
    # Only the owner of the company; a deputy gets it for some days (`deputies.py`).
    Permission(OFFERS_APPROVE, "Zatwierdzanie ofert", set()),
    # Whom else it concerns is an open question (docs/16, K22).
    Permission(OFFERS_SEND_UNAPPROVED, "Wysłanie oferty bez szefa", set()),
    # The same switch as for costs in the catalog, so one person has one switch.
    Permission(OFFERS_VIEW_COST, "Ceny zakupu", {Role.SALES}, switch=SwitchKind.PURCHASE_PRICES),
)


def offers_of(user: StaffUser, offers: QuerySet[Offer]) -> QuerySet[Offer]:
    return offers.filter(line__in=lines_switched_on(user))


# Versions have no rule of their own, so they are read only through their offer.
RECORD_RULES: tuple[tuple[type[Model], RecordRule[Any]], ...] = ((Offer, offers_of),)
