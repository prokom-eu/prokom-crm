"""Things and work sold together (step 1.12)."""

from decimal import Decimal
from typing import Any

import pytest

from apps.catalog.application.commands import add_bundle, change_bundle
from apps.catalog.application.dto import ItemData
from apps.catalog.application.errors import (
    BundleEmptyError,
    BundleItemError,
    BundleNameTakenError,
    CatalogChangedError,
)
from apps.catalog.application.queries import bundle_list
from apps.catalog.models import Bundle, BundleItem
from apps.catalog.tests.builders import as_, boss, bundle, product, service
from core.domain.ids import new_id

pytestmark = pytest.mark.django_db


def test_bundle_shows_its_things_in_order() -> None:
    bundle()

    (shown,) = bundle_list(boss())

    assert shown.name == "Laptop do biura"
    assert [(one.name, one.unit, one.quantity) for one in shown.items] == [
        ("Router ćwiczebny", "szt.", Decimal(1)),
        ("Godzina pracy", "godzina", Decimal(1)),
    ]


def test_change_replaces_the_whole_bundle() -> None:
    added = bundle()
    work = service("Szkolenie")
    items = [ItemData(service_id=work.pk, quantity=Decimal("1.5"))]

    change_bundle(as_(boss()), bundle_id=added.pk, version=1, name="Kasa na start", items=items)

    (shown,) = bundle_list(boss())
    assert (shown.name, shown.version, len(shown.items)) == ("Kasa na start", 2, 1)
    assert (shown.items[0].service_id, shown.items[0].quantity) == (work.pk, Decimal("1.5"))
    with pytest.raises(CatalogChangedError):
        change_bundle(as_(boss()), bundle_id=added.pk, version=1, name="Inny", items=items)


def test_bundle_without_sense_is_refused() -> None:
    thing, work = product(), service()
    wrong = [
        ItemData(),
        ItemData(product_id=thing.pk, service_id=work.pk),
        ItemData(product_id=new_id()),
        ItemData(service_id=thing.pk),
        ItemData(product_id=thing.pk, quantity=Decimal(0)),
    ]

    for item in wrong:
        with pytest.raises(BundleItemError):
            add_bundle(as_(boss()), name="Zestaw", items=[item])
    with pytest.raises(BundleEmptyError):
        add_bundle(as_(boss()), name="Zestaw", items=[])
    assert not Bundle.objects.exists()


def test_refused_change_leaves_the_bundle_as_it_was() -> None:
    added, other = bundle(), bundle("Kasa na start")
    items = [ItemData(product_id=product().pk)]

    with pytest.raises(BundleNameTakenError):
        change_bundle(
            as_(boss()), bundle_id=other.pk, version=1, name="laptop do BIURA", items=items
        )

    assert BundleItem.objects.filter(bundle=other).count() == 2
    assert BundleItem.objects.filter(bundle=added).count() == 2


def test_bundles_take_the_same_number_of_queries_for_any_length(
    django_assert_num_queries: Any,
) -> None:
    user = boss()
    for name in ("Laptop do biura", "Kasa na start", "Telefon z ochroną"):
        bundle(name)

    with django_assert_num_queries(2):
        assert len(bundle_list(user)) == 3
