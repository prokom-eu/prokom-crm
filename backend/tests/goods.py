"""Products and services for tests of the apps that sell them (why here: `tests/company.py`)."""

from dataclasses import replace
from typing import Any

from apps.catalog.application.commands import add_purchase_price, change_product
from apps.catalog.application.dto import Parameter, ProductData
from apps.catalog.models import Product
from apps.catalog.tests.builders import TODAY, as_, boss, pln, price, priced, product, service
from core.domain.money import Money

__all__ = ["TODAY", "Parameter", "change", "new_price", "pln", "priced", "product", "service"]


def change(thing: Product, name: str, **fields: Any) -> None:
    change_product(
        as_(boss()),
        product_id=thing.pk,
        version=thing.version,
        product=ProductData(name=name, **fields),
    )


def new_price(
    thing: Product, net: str, *, currency: str = "PLN", supplier: str = "", **fields: Any
) -> None:
    paid = price(net, supplier=supplier, **fields)
    if currency != "PLN":
        paid = replace(paid, net=Money(paid.net.amount, currency))
    add_purchase_price(as_(boss()), product_id=thing.pk, price=paid)
