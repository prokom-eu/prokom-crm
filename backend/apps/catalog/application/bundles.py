"""Things and work sold together."""

from collections.abc import Sequence
from uuid import UUID

from apps.catalog.application.dto import ItemData
from apps.catalog.application.errors import (
    BundleEmptyError,
    BundleItemError,
    BundleNameTakenError,
)
from apps.catalog.application.events import BUNDLE_ADDED, BUNDLE_CHANGED
from apps.catalog.application.writing import locked, required_name
from apps.catalog.models import Bundle, BundleItem, Product, Service
from apps.catalog.permissions import CATALOG_EDIT
from core.actions.application.command import command
from core.actions.application.context import Context
from core.domain.ids import ObjectRef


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
    if Bundle.objects.filter(name__iexact=bundle.name).exclude(pk=bundle.pk).exists():
        raise BundleNameTakenError
    if not items:
        raise BundleEmptyError
    for item in items:
        _require_one_known_thing(item)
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


def _require_one_known_thing(item: ItemData) -> None:
    if (item.product_id is None) == (item.service_id is None) or item.quantity <= 0:
        raise BundleItemError
    products = Product.objects.filter(pk=item.product_id) if item.product_id else None
    services = Service.objects.filter(pk=item.service_id) if item.service_id else None
    if not (products or services):
        raise BundleItemError
