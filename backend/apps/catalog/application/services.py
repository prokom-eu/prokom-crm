"""Work and its rates: the price list of services."""

from uuid import UUID

from apps.catalog.application.dto import RateData, ServiceData
from apps.catalog.application.errors import RateInThePastError
from apps.catalog.application.events import RATE_SET, SERVICE_ADDED, SERVICE_CHANGED
from apps.catalog.application.writing import (
    known_rate,
    locked,
    not_negative,
    required_name,
    required_unit,
    save_change,
    set_fields,
    today,
)
from apps.catalog.models import Service, ServiceRate
from apps.catalog.permissions import CATALOG_SET_RATES
from core.actions.application.command import command
from core.actions.application.context import Context
from core.domain.ids import ObjectRef


@command(
    name="catalog.add_service",
    description="Dodaje usługę do cennika",
    permission=CATALOG_SET_RATES,
    emits=SERVICE_ADDED.name,
    idempotent=True,
    human_only=True,
)
def add_service(ctx: Context, *, service: ServiceData, rate: RateData) -> UUID:
    added = Service(created_at=ctx.clock.now())
    set_fields(added, _fields(ctx, service))
    added.save()
    _add_rate(ctx, added, rate)
    ctx.record(SERVICE_ADDED.name, subject=ObjectRef("service", added.pk))
    return added.pk


@command(
    name="catalog.change_service",
    description="Zmienia opis usługi w cenniku",
    permission=CATALOG_SET_RATES,
    emits=SERVICE_CHANGED.name,
    idempotent=False,
    human_only=True,
)
def change_service(ctx: Context, *, service_id: UUID, version: int, service: ServiceData) -> None:
    changed = locked(Service, service_id, version)
    fields = set_fields(changed, _fields(ctx, service))
    save_change(changed, fields)
    ctx.record(
        SERVICE_CHANGED.name, subject=ObjectRef("service", service_id), data={"fields": fields}
    )


@command(
    name="catalog.set_rate",
    description="Ustala nową stawkę usługi",
    permission=CATALOG_SET_RATES,
    emits=RATE_SET.name,
    idempotent=True,
    human_only=True,
)
def set_rate(ctx: Context, *, service_id: UUID, rate: RateData) -> UUID:
    """The earlier rates stay, so the price list of any past day can still be read."""
    service = locked(Service, service_id)
    if rate.valid_from < today(ctx):
        raise RateInThePastError
    added = _add_rate(ctx, service, rate)
    ctx.record(
        RATE_SET.name,
        subject=ObjectRef("service", service.pk),
        data={"net": str(rate.net.amount), "valid_from": rate.valid_from.isoformat()},
    )
    return added.pk


def _add_rate(ctx: Context, service: Service, rate: RateData) -> ServiceRate:
    return ServiceRate.objects.create(
        service=service,
        net=not_negative(rate.net).amount,
        cost_net=not_negative(rate.cost_net).amount,
        minutes=rate.minutes,
        is_example=rate.is_example,
        valid_from=rate.valid_from,
        added_by=ctx.require_person(),
        added_at=ctx.clock.now(),
    )


def _fields(ctx: Context, service: ServiceData) -> dict[str, object]:
    return {
        "name": required_name(service.name),
        "description": service.description.strip(),
        "line": service.line or "",
        "unit": required_unit(service.unit),
        "vat_rate": known_rate(ctx, service.vat_rate),
    }
