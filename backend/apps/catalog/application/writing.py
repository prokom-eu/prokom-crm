"""Steps shared by the actions of the catalog."""

from collections.abc import Mapping
from datetime import date
from typing import Any
from uuid import UUID

from apps.catalog.application.errors import (
    CatalogChangedError,
    CatalogNameMissingError,
    CatalogUnchangedError,
    InvalidAmountOfMoneyError,
    UnitMissingError,
)
from apps.catalog.models import Bundle, Product, Service
from core.actions.application.context import Context
from core.calendar.business_calendar import COMPANY_ZONE
from core.domain.money import Money, vat_rate_on
from core.permissions.application.records import RecordDeniedError


def today(ctx: Context) -> date:
    return ctx.clock.now().astimezone(COMPANY_ZONE).date()


def locked[M: (Product, Service, Bundle)](
    model: type[M], pk: UUID, version: int | None = None
) -> M:
    """Nobody else changes it until the end of the action."""
    # why: `no_key`, so an offer that only points at it does not have to wait.
    found = model.objects.select_for_update(no_key=True).filter(pk=pk).first()
    if found is None:
        raise RecordDeniedError
    if version is not None and found.version != version:
        raise CatalogChangedError
    return found


def set_fields(record: Product | Service | Bundle, wanted: Mapping[str, Any]) -> list[str]:
    """Returns the names of the fields that differ."""
    changed = sorted(name for name, value in wanted.items() if getattr(record, name) != value)
    for name in changed:
        setattr(record, name, wanted[name])
    return changed


def save_change(record: Product | Service, changed: list[str]) -> None:
    if not changed:
        raise CatalogUnchangedError
    record.version += 1
    record.save()


def required_name(text: str) -> str:
    name = " ".join(text.split())
    if not name:
        raise CatalogNameMissingError
    return name


def required_unit(text: str) -> str:
    unit = text.strip()
    if not unit:
        raise UnitMissingError
    return unit


def known_rate(ctx: Context, code: str) -> str:
    return vat_rate_on(code, today(ctx)).code


def not_negative(money: Money) -> Money:
    if money.amount < 0:
        raise InvalidAmountOfMoneyError
    return money
