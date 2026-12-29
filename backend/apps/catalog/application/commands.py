"""Changes of the catalog: products, purchase prices, services with their rates, and bundles."""

from collections.abc import Sequence
from datetime import date, datetime
from uuid import UUID

from apps.catalog.application.dto import (
    ImportedProduct,
    ImportResult,
    ItemData,
    PriceData,
    ProductData,
    RateData,
    ServiceData,
)
from apps.catalog.application.errors import (
    BundleEmptyError,
    BundleItemError,
    BundleNameTakenError,
    InternalParameterError,
    InvalidImportError,
    PriceEndsTooEarlyError,
    RateInThePastError,
    ServiceNotInPolishMoneyError,
)
from apps.catalog.application.events import (
    BUNDLE_ADDED,
    BUNDLE_CHANGED,
    CATALOG_IMPORTED,
    PRICE_ADDED,
    PRODUCT_ADDED,
    PRODUCT_CHANGED,
    RATE_SET,
    SERVICE_ADDED,
    SERVICE_CHANGED,
)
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
from apps.catalog.domain.ean import Ean
from apps.catalog.domain.kinds import ProductSource
from apps.catalog.domain.parameters import says_what_is_ours
from apps.catalog.models import Bundle, BundleItem, Product, PurchasePrice, ServiceItem, ServiceRate
from apps.catalog.permissions import CATALOG_EDIT, CATALOG_SET_RATES, CATALOG_VIEW_COST
from core.actions.application.command import command
from core.actions.application.context import Context
from core.domain.errors import DomainError
from core.domain.ids import ObjectRef, new_id
from core.domain.text import plain_text
from core.locks import lock_name

_LONGEST_SEARCH_TEXT = 600
# Enough to correct a file; the same mistake in every row says nothing more.
_MOST_REASONS = 50


@command(
    name="catalog.add_product",
    description="Dodaje produkt do katalogu",
    permission=CATALOG_EDIT,
    emits=PRODUCT_ADDED.name,
    idempotent=True,
    human_only=False,
)
def add_product(ctx: Context, *, product: ProductData) -> UUID:
    added = Product(source=ProductSource.MANUAL, created_at=ctx.clock.now())
    set_fields(added, _product_fields(ctx, product))
    added.save()
    ctx.record(PRODUCT_ADDED.name, subject=ObjectRef("product", added.pk))
    return added.pk


@command(
    name="catalog.change_product",
    description="Zmienia produkt w katalogu",
    permission=CATALOG_EDIT,
    emits=PRODUCT_CHANGED.name,
    idempotent=False,
    human_only=False,
)
def change_product(ctx: Context, *, product_id: UUID, version: int, product: ProductData) -> None:
    changed = locked(Product, product_id, version)
    fields = set_fields(changed, _product_fields(ctx, product))
    save_change(changed, fields)
    shown = [name for name in fields if name not in {"search_text", "ean_is_valid"}]
    ctx.record(
        PRODUCT_CHANGED.name, subject=ObjectRef("product", product_id), data={"fields": shown}
    )


@command(
    name="catalog.add_purchase_price",
    description="Zapisuje nową cenę zakupu produktu",
    permission=CATALOG_VIEW_COST,
    emits=PRICE_ADDED.name,
    idempotent=True,
    # The profit of an offer comes from it (docs/05 §4).
    human_only=True,
)
def add_purchase_price(ctx: Context, *, product_id: UUID, price: PriceData) -> UUID:
    """The earlier prices stay: an old offer has to say what we knew then."""
    # why: the right to costs is the declared one, because it also guards a repeated answer.
    ctx.require_right(CATALOG_EDIT)
    product = locked(Product, product_id)
    if price.valid_to and price.valid_to < price.valid_from:
        raise PriceEndsTooEarlyError
    added = PurchasePrice.objects.create(
        product=product,
        supplier=price.supplier.strip(),
        net=not_negative(price.net).amount,
        currency=price.net.currency,
        source=price.source,
        valid_from=price.valid_from,
        valid_to=price.valid_to,
        added_by=ctx.require_person(),
        added_at=ctx.clock.now(),
    )
    ctx.record(
        PRICE_ADDED.name,
        subject=ObjectRef("product", product.pk),
        data={"source": price.source, "valid_from": price.valid_from.isoformat()},
    )
    return added.pk


@command(
    name="catalog.import",
    description="Wczytuje produkty z pliku do katalogu",
    permission=CATALOG_EDIT,
    emits=CATALOG_IMPORTED.name,
    idempotent=False,
    human_only=True,
)
def import_products(ctx: Context, *, products: Sequence[ImportedProduct]) -> ImportResult:
    """All or nothing. The same file read again adds nothing."""
    now, read, reasons = ctx.clock.now(), {}, []
    for row, product in enumerate(products, start=1):
        key = product.key.strip()
        try:
            added = _imported(ctx, key, product, now)
        except DomainError as error:
            reasons.append(f"{row}:{error.code}")
            continue
        if not key or key in read:
            reasons.append(f"{row}:{'repeated_key' if key else 'key_missing'}")
        read[key] = added
    if reasons:
        raise InvalidImportError(reasons=reasons[:_MOST_REASONS])
    # why: the file sent twice at once; the second one waits and finds the products of the first.
    lock_name("catalog.import")
    known = {*Product.objects.filter(import_key__in=read).values_list("import_key", flat=True)}
    new = [product for key, product in read.items() if key not in known]
    Product.objects.bulk_create(new)
    result = ImportResult(
        added=len(new),
        skipped=len(products) - len(new),
        wrong_eans=sum(not one.ean_is_valid for one in new),
    )
    ctx.record(
        CATALOG_IMPORTED.name,
        subject=ObjectRef("catalog_import", new_id()),
        data={
            "added": result.added,
            "skipped": result.skipped,
            "wrong_eans": result.wrong_eans,
        },
    )
    return result


def _imported(ctx: Context, key: str, product: ImportedProduct, now: datetime) -> Product:
    added = Product(source=ProductSource.IMPORT, import_key=key, created_at=now)
    set_fields(added, _product_fields(ctx, product))
    if any(says_what_is_ours(one.name) for one in product.parameters):
        # why: everybody sees parameters, also the customer in an offer.
        raise InternalParameterError
    return added


def _product_fields(ctx: Context, product: ProductData) -> dict[str, object]:
    ean = Ean.read(product.ean)
    name = required_name(product.name)
    text = plain_text(f"{name} {product.brand} {product.maker_symbol}")
    return {
        "name": name,
        "ean": ean.value,
        "ean_is_valid": ean.is_valid,
        "maker_symbol": product.maker_symbol.strip(),
        "brand": product.brand.strip(),
        "category": product.category.strip(),
        "parameters": [[one.name.strip(), one.value.strip()] for one in product.parameters],
        "vat_rate": known_rate(ctx, product.vat_rate),
        "unit": required_unit(product.unit),
        "search_text": text[:_LONGEST_SEARCH_TEXT],
    }


@command(
    name="catalog.add_service",
    description="Dodaje usługę do cennika",
    permission=CATALOG_SET_RATES,
    emits=SERVICE_ADDED.name,
    idempotent=True,
    human_only=True,
)
def add_service(ctx: Context, *, service: ServiceData, rate: RateData) -> UUID:
    """Its first rate counts from today, so the service is on the list at once."""
    added = ServiceItem(created_at=ctx.clock.now())
    set_fields(added, _service_fields(ctx, service))
    added.save()
    _add_rate(ctx, added, rate, today(ctx))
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
    changed = locked(ServiceItem, service_id, version)
    fields = set_fields(changed, _service_fields(ctx, service))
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
def set_rate(ctx: Context, *, service_id: UUID, rate: RateData, valid_from: date) -> UUID:
    """The earlier rates stay, so the price list of any past day can still be read."""
    service = locked(ServiceItem, service_id)
    if valid_from < today(ctx):
        raise RateInThePastError
    added = _add_rate(ctx, service, rate, valid_from)
    ctx.record(
        RATE_SET.name,
        subject=ObjectRef("service", service.pk),
        data={"net": str(rate.net.amount), "valid_from": valid_from.isoformat()},
    )
    return added.pk


def _add_rate(ctx: Context, service: ServiceItem, rate: RateData, valid_from: date) -> ServiceRate:
    if {rate.net.currency, rate.cost_net.currency} != {"PLN"}:
        raise ServiceNotInPolishMoneyError
    return ServiceRate.objects.create(
        service=service,
        net=not_negative(rate.net).amount,
        cost_net=not_negative(rate.cost_net).amount,
        minutes=rate.minutes,
        is_example=rate.is_example,
        valid_from=valid_from,
        added_by=ctx.require_person(),
        added_at=ctx.clock.now(),
    )


def _service_fields(ctx: Context, service: ServiceData) -> dict[str, object]:
    return {
        "name": required_name(service.name),
        "description": service.description.strip(),
        "line": service.line or "",
        "unit": required_unit(service.unit),
        "vat_rate": known_rate(ctx, service.vat_rate),
    }


@command(
    name="catalog.add_bundle",
    description="Dodaje zestaw do katalogu",
    permission=CATALOG_EDIT,
    emits=BUNDLE_ADDED.name,
    idempotent=True,
    human_only=False,
)
def add_bundle(ctx: Context, *, name: str, items: Sequence[ItemData]) -> UUID:
    bundle = Bundle(created_at=ctx.clock.now())
    _write(bundle, name, items)
    ctx.record(BUNDLE_ADDED.name, subject=ObjectRef("bundle", bundle.pk))
    return bundle.pk


@command(
    name="catalog.change_bundle",
    description="Zmienia nazwę i skład zestawu",
    permission=CATALOG_EDIT,
    emits=BUNDLE_CHANGED.name,
    idempotent=False,
    human_only=False,
)
def change_bundle(
    ctx: Context, *, bundle_id: UUID, version: int, name: str, items: Sequence[ItemData]
) -> None:
    """The whole bundle as it should be. An offer has a copy, so nothing old changes."""
    bundle = locked(Bundle, bundle_id, version)
    bundle.version += 1
    bundle.items.all().delete()
    _write(bundle, name, items)
    ctx.record(BUNDLE_CHANGED.name, subject=ObjectRef("bundle", bundle.pk))


def _write(bundle: Bundle, name: str, items: Sequence[ItemData]) -> None:
    bundle.name = required_name(name)
    # why: two people may give one name at once, and then there is no row to lock.
    lock_name("catalog.bundle_name")
    if Bundle.objects.filter(name__iexact=bundle.name).exclude(pk=bundle.pk).exists():
        raise BundleNameTakenError
    if not items:
        raise BundleEmptyError
    _require_known_things(items)
    bundle.save()
    BundleItem.objects.bulk_create(
        BundleItem(
            bundle=bundle,
            position=position,
            product_id=item.product_id,
            service_id=item.service_id,
            quantity=item.quantity,
        )
        for position, item in enumerate(items, start=1)
    )


def _require_known_things(items: Sequence[ItemData]) -> None:
    for item in items:
        if (item.product_id is None) == (item.service_id is None) or item.quantity <= 0:
            raise BundleItemError
    products = {item.product_id for item in items if item.product_id}
    services = {item.service_id for item in items if item.service_id}
    known = (
        Product.objects.filter(pk__in=products).count()
        + ServiceItem.objects.filter(pk__in=services).count()
    )
    if known != len(products) + len(services):
        raise BundleItemError
