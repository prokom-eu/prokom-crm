"""What other apps may ask when they copy things into their own records (docs/03 §3)."""

from collections.abc import Collection
from dataclasses import dataclass, field
from datetime import date
from uuid import UUID

from apps.catalog.application.queries import prices_in_force
from apps.catalog.models import Product, PurchasePrice, ServiceItem, ServiceRate
from apps.catalog.permissions import CATALOG_VIEW
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.domain.money import Money
from core.permissions.application.access import require_permission


@dataclass(frozen=True, slots=True)
class CostOnDay:
    """What one piece costs the company, net. Without the supplier, who is a secret of its own."""

    net: Money = field(repr=False)
    source: str = field(repr=False)
    # None for a cost that stays in force until somebody changes it.
    known_since: date | None
    valid_to: date | None


@dataclass(frozen=True, slots=True, kw_only=True)
class ToCopy:
    """A product or a service, with everything that a line of an offer takes from it."""

    id: UUID
    name: str
    description: str = ""
    parameters: tuple[tuple[str, str], ...] = ()
    unit: str
    vat_rate: str
    # The price of a service; a product has none until somebody names it.
    net: Money | None = None
    # why: given also to a person without the right to costs. It is copied into a line of an
    # offer, so that its profit is known whoever has added the line. The app that copies it shows
    # it to nobody without `offers.view_cost`; never put it in an answer directly.
    cost: CostOnDay | None = field(repr=False)


def products_to_copy(user: StaffUser, ids: Collection[UUID], *, day: date) -> dict[UUID, ToCopy]:
    """Those that exist, all at once, so a long offer asks as often as a short one."""
    require_permission(user, CATALOG_VIEW)
    newest = prices_in_force(day).filter(product__in=ids)
    prices = newest.order_by("product", "-valid_from", "-pk").distinct("product")
    costs = {one.product_id: _paid(one) for one in prices}
    return {
        one.pk: ToCopy(
            id=one.pk,
            name=one.name,
            parameters=tuple((name, value) for name, value in one.parameters),
            unit=one.unit,
            vat_rate=one.vat_rate,
            cost=costs.get(one.pk),
        )
        for one in Product.objects.filter(pk__in=ids)
    }


def services_to_copy(
    user: StaffUser, ids: Collection[UUID], *, day: date, line: BusinessLine
) -> dict[UUID, ToCopy]:
    """Those on the price list of this line on that day; some services are for every line."""
    require_permission(user, CATALOG_VIEW)
    known = ServiceRate.objects.filter(service__in=ids, valid_from__lte=day)
    newest = known.order_by("service", "-valid_from", "-pk").distinct("service")
    rates = {one.service_id: one for one in newest}
    return {
        one.pk: ToCopy(
            id=one.pk,
            name=one.name,
            description=one.description,
            unit=one.unit,
            vat_rate=one.vat_rate,
            net=Money(rates[one.pk].net),
            cost=CostOnDay(Money(rates[one.pk].cost_net), "SERVICE_RATE", None, None),
        )
        for one in ServiceItem.objects.filter(pk__in=rates.keys(), line__in=(line, ""))
    }


def _paid(price: PurchasePrice) -> CostOnDay:
    net = Money(price.net, price.currency)
    return CostOnDay(net, price.source, price.valid_from, price.valid_to)
