from collections.abc import Sequence
from datetime import date
from uuid import UUID

from django.db.models import Prefetch, Q, QuerySet

from apps.catalog.application.dto import (
    BundleItemShown,
    BundleShown,
    Parameter,
    PriceOnDay,
    ProductCard,
    ProductPage,
    ProductRow,
    ServiceOnDay,
)
from apps.catalog.domain.ean import Ean
from apps.catalog.domain.kinds import PriceSource
from apps.catalog.models import Bundle, BundleItem, Product, PurchasePrice, ServiceItem, ServiceRate
from apps.catalog.permissions import CATALOG_VIEW, CATALOG_VIEW_COST
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.domain.money import Money
from core.domain.text import plain_text
from core.permissions.application.access import has_permission, require_permission
from core.permissions.application.records import RecordDeniedError

PAGE = 50


def product_list(user: StaffUser, *, text: str = "", after: UUID | None = None) -> ProductPage:
    """`after` is the last product that the person already has on the screen."""
    require_permission(user, CATALOG_VIEW)
    found = _found(text)
    if after:
        last = Product.objects.filter(pk=after).first()
        if last is None:
            raise RecordDeniedError
        found = found.filter(Q(name__gt=last.name) | Q(name=last.name, pk__gt=last.pk))
    read = list(found.order_by("name", "pk")[: PAGE + 1])
    return ProductPage(tuple(map(_row, read[:PAGE])), has_more=len(read) > PAGE)


def product_card(user: StaffUser, product_id: UUID, *, day: date) -> ProductCard:
    require_permission(user, CATALOG_VIEW)
    product = Product.objects.filter(pk=product_id).first()
    if product is None:
        raise RecordDeniedError
    sees_costs = has_permission(user, CATALOG_VIEW_COST)
    prices = _newest_first(product.prices.all()) if sees_costs else None
    current = _on_day(product.pk, day) if sees_costs else None
    return ProductCard(
        id=product.pk,
        version=product.version,
        name=product.name,
        ean=product.ean,
        ean_is_valid=product.ean_is_valid,
        maker_symbol=product.maker_symbol,
        brand=product.brand,
        category=product.category,
        parameters=tuple(Parameter(name, value) for name, value in product.parameters),
        vat_rate=product.vat_rate,
        unit=product.unit,
        prices=None if prices is None else tuple(map(_price, prices)),
        current_price_id=current.pk if current else None,
    )


def purchase_price_on(user: StaffUser, product_id: UUID, day: date) -> PriceOnDay | None:
    """The newest one in force on that day, or None when nobody knows it."""
    require_permission(user, CATALOG_VIEW_COST)
    price = _on_day(product_id, day)
    return _price(price) if price else None


def service_list(
    user: StaffUser, *, day: date, line: BusinessLine | None = None
) -> list[ServiceOnDay]:
    """The price list on that day. A line also gets the services of every line."""
    require_permission(user, CATALOG_VIEW)
    known = ServiceRate.objects.filter(valid_from__lte=day).order_by("-valid_from", "-pk")
    services = ServiceItem.objects.prefetch_related(Prefetch("rates", known, to_attr="until_day"))
    if line:
        services = services.filter(line__in=(line, ""))
    shows_cost = has_permission(user, CATALOG_VIEW_COST)
    return [
        _service(service, rates[0], shows_cost=shows_cost)
        for service in services.order_by("name", "pk")
        if (rates := _until_day(service))
    ]


def bundle_list(user: StaffUser) -> list[BundleShown]:
    require_permission(user, CATALOG_VIEW)
    items = BundleItem.objects.select_related("product", "service").order_by("position")
    bundles = Bundle.objects.prefetch_related(Prefetch("items", items)).order_by("name", "pk")
    return [
        BundleShown(one.pk, one.version, one.name, tuple(map(_item, one.items.all())))
        for one in bundles
    ]


def _found(text: str) -> QuerySet[Product]:
    """Every word of the text, in any order, or the number under the bar code."""
    if not text.strip():
        return Product.objects.all()
    words = plain_text(text).split()
    if not words:
        return Product.objects.none()
    by_words = Q()
    for word in words:
        by_words &= Q(search_text__contains=word)
    return Product.objects.filter(by_words | Q(ean=Ean.read(text).value))


def _on_day(product_id: UUID, day: date) -> PurchasePrice | None:
    return _newest_first(prices_in_force(day).filter(product=product_id)).first()


def prices_in_force(day: date) -> QuerySet[PurchasePrice]:
    """Of every product. Two of them may overlap; then the newest one counts."""
    return PurchasePrice.objects.filter(valid_from__lte=day).filter(
        Q(valid_to=None) | Q(valid_to__gte=day)
    )


def _newest_first(prices: QuerySet[PurchasePrice]) -> QuerySet[PurchasePrice]:
    return prices.order_by("-valid_from", "-pk")


def _until_day(service: ServiceItem) -> Sequence[ServiceRate]:
    rates: Sequence[ServiceRate] = getattr(service, "until_day", ())
    return rates


def _row(product: Product) -> ProductRow:
    return ProductRow(
        id=product.pk,
        name=product.name,
        brand=product.brand,
        maker_symbol=product.maker_symbol,
        ean=product.ean,
        ean_is_valid=product.ean_is_valid,
        category=product.category,
        unit=product.unit,
        vat_rate=product.vat_rate,
    )


def _price(price: PurchasePrice) -> PriceOnDay:
    return PriceOnDay(
        id=price.pk,
        net=Money(price.net, price.currency),
        supplier=price.supplier,
        source=PriceSource(price.source),
        valid_from=price.valid_from,
        valid_to=price.valid_to,
    )


def _service(service: ServiceItem, rate: ServiceRate, *, shows_cost: bool) -> ServiceOnDay:
    return ServiceOnDay(
        id=service.pk,
        version=service.version,
        name=service.name,
        description=service.description,
        line=BusinessLine(service.line) if service.line else None,
        unit=service.unit,
        vat_rate=service.vat_rate,
        net=Money(rate.net),
        cost_net=Money(rate.cost_net) if shows_cost else None,
        minutes=rate.minutes,
        is_example=rate.is_example,
        valid_from=rate.valid_from,
    )


def _item(item: BundleItem) -> BundleItemShown:
    thing = item.product or item.service
    if thing is None:
        # Two constraints of the database say that it cannot happen.
        raise AssertionError
    return BundleItemShown(item.product_id, item.service_id, thing.name, thing.unit, item.quantity)
