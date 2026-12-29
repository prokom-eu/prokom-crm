"""Products and services for tests. Names and amounts are made up."""

from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID

from apps.catalog.application.bundles import add_bundle
from apps.catalog.application.dto import ItemData, PriceData, ProductData, RateData, ServiceData
from apps.catalog.application.products import add_product, add_purchase_price
from apps.catalog.application.services import add_service
from apps.catalog.domain.kinds import PriceSource
from apps.catalog.models import Bundle, Product, Service
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK, staff
from core.domain.ids import new_id
from core.domain.money import Money
from core.permissions.roles import Role

EAN = "5901234123457"
# The day of `CLOCK`.
TODAY = date(2027, 1, 14)


def boss() -> StaffUser:
    return StaffUser.objects.filter(role=Role.OWNER).first() or staff(
        "wlasciciel@example.test", role=Role.OWNER
    )


def as_(user: StaffUser, key: str = "") -> Context:
    return Context.for_person(user, clock=CLOCK, idempotency_key=key or str(new_id()))


def pln(amount: str) -> Money:
    return Money(Decimal(amount))


def price(net: str = "100.00", valid_from: date = TODAY, **fields: Any) -> PriceData:
    return PriceData(net=pln(net), source=PriceSource.MANUAL, valid_from=valid_from, **fields)


def rate(net: str = "150.00", valid_from: date = TODAY, **fields: Any) -> RateData:
    wanted = {"cost_net": pln("62.00"), "minutes": 60, **fields}
    return RateData(net=pln(net), valid_from=valid_from, **wanted)


def product(name: str = "Router ćwiczebny", **fields: Any) -> Product:
    added: UUID = add_product(as_(boss()), product=ProductData(name=name, **fields))
    return Product.objects.get(pk=added)


def priced(net: str = "100.00", valid_from: date = TODAY, **fields: Any) -> Product:
    added = product()
    add_purchase_price(as_(boss()), product_id=added.pk, price=price(net, valid_from, **fields))
    return added


def service(name: str = "Godzina pracy", **fields: Any) -> Service:
    data = ServiceData(name=name, **{"unit": "godzina", **fields})
    return Service.objects.get(pk=add_service(as_(boss()), service=data, rate=rate()))


def bundle(name: str = "Laptop do biura") -> Bundle:
    items = [ItemData(product_id=product().pk), ItemData(service_id=service().pk)]
    return Bundle.objects.get(pk=add_bundle(as_(boss()), name=name, items=items))
