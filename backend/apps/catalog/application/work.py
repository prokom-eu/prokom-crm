"""What other apps may ask when they copy things into their own records (docs/03 §3)."""

from dataclasses import dataclass, field
from datetime import date
from uuid import UUID

from apps.catalog.application.queries import _on_day
from apps.catalog.models import ServiceRate
from core.domain.money import Money


@dataclass(frozen=True, slots=True)
class CostOnDay:
    """What one piece costs the company, net. Without the supplier, who is a secret of its own."""

    net: Money = field(repr=False)
    source: str
    # None for a cost that stays in force until somebody changes it.
    known_since: date | None
    valid_to: date | None


# why: these two ask nobody for a right. The cost is copied into a line of an offer, so that its
# profit is known also when somebody without the right to costs has added the line. The app that
# copies it shows it to nobody without `offers.view_cost`; never put it in an answer directly.


def product_cost(product_id: UUID, day: date) -> CostOnDay | None:
    price = _on_day(product_id, day)
    if price is None:
        return None
    return CostOnDay(
        Money(price.net, price.currency), price.source, price.valid_from, price.valid_to
    )


def service_cost(service_id: UUID, day: date) -> CostOnDay | None:
    rates = ServiceRate.objects.filter(service=service_id, valid_from__lte=day)
    rate = rates.order_by("-valid_from", "-pk").first()
    return CostOnDay(Money(rate.cost_net), "SERVICE_RATE", None, None) if rate else None
