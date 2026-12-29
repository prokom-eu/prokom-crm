"""Products and what we paid for them."""

from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from apps.catalog.application.dto import ImportedProduct, ImportResult, PriceData, ProductData
from apps.catalog.application.errors import InvalidImportError, PriceEndsTooEarlyError
from apps.catalog.application.events import (
    CATALOG_IMPORTED,
    PRICE_ADDED,
    PRODUCT_ADDED,
    PRODUCT_CHANGED,
)
from apps.catalog.application.writing import (
    known_rate,
    locked,
    not_negative,
    required_name,
    required_unit,
    save_change,
    set_fields,
)
from apps.catalog.domain.ean import Ean
from apps.catalog.domain.kinds import ProductSource
from apps.catalog.models import Product, PurchasePrice
from apps.catalog.permissions import CATALOG_EDIT, CATALOG_VIEW_COST
from core.actions.application.command import command
from core.actions.application.context import Context
from core.domain.errors import DomainError
from core.domain.ids import ObjectRef, new_id
from core.domain.text import plain_text

_LONGEST_SEARCH_TEXT = 600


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
    set_fields(added, _fields(ctx, product))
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
    fields = set_fields(changed, _fields(ctx, product))
    save_change(changed, fields)
    shown = [name for name in fields if name not in {"search_text", "ean_is_valid"}]
    ctx.record(
        PRODUCT_CHANGED.name, subject=ObjectRef("product", product_id), data={"fields": shown}
    )


@command(
    name="catalog.add_purchase_price",
    description="Zapisuje nową cenę zakupu produktu",
    permission=CATALOG_EDIT,
    emits=PRICE_ADDED.name,
    idempotent=True,
    human_only=False,
)
def add_purchase_price(ctx: Context, *, product_id: UUID, price: PriceData) -> UUID:
    """The earlier prices stay: an old offer has to say what we knew then."""
    # why: whoever may not see costs could otherwise change them without knowing.
    ctx.require_right(CATALOG_VIEW_COST)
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
    known = {*Product.objects.exclude(import_key="").values_list("import_key", flat=True)}
    now, new = ctx.clock.now(), []
    for number, product in enumerate(products, start=1):
        added = _imported(ctx, number, product, now)
        if added.import_key not in known:
            new.append(added)
    if len({one.import_key for one in new}) != len(new):
        raise InvalidImportError(row=0, problem="repeated_key")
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


def _imported(ctx: Context, number: int, product: ImportedProduct, now: datetime) -> Product:
    key = product.key.strip()
    if not key:
        raise InvalidImportError(row=number, problem="key_missing")
    added = Product(source=ProductSource.IMPORT, import_key=key, created_at=now)
    try:
        set_fields(added, _fields(ctx, product))
    except DomainError as error:
        raise InvalidImportError(row=number, problem=error.code) from error
    return added


def _fields(ctx: Context, product: ProductData) -> dict[str, object]:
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
