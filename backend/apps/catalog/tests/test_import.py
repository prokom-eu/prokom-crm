"""The starting catalog from a file (step 1.12, KA 4)."""

from dataclasses import replace

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings

from apps.catalog.application.commands import import_products
from apps.catalog.application.dto import ImportedProduct, ImportResult, Parameter
from apps.catalog.application.errors import InvalidImportError
from apps.catalog.models import BundleItem, Product, ServiceItem, ServiceRate
from apps.catalog.tests.builders import EAN, as_, boss
from core.auth.management.commands import seed_demo
from core.auth.tests.builders import staff
from core.events.models import Event
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db
ROUTER = ImportedProduct(key="101", name="Router ćwiczebny", ean=EAN)
CAMERA = ImportedProduct(key="102", name="Kamera ćwiczebna", ean="123")


def read(*products: ImportedProduct) -> ImportResult:
    return import_products(as_(boss()), products=products)


def test_same_file_twice_adds_the_products_once() -> None:
    first = read(ROUTER, CAMERA)
    Product.objects.filter(import_key="101").update(name="Poprawiona przez człowieka")

    second = read(ROUTER, CAMERA, ImportedProduct(key="103", name="Nowy"))

    assert first == ImportResult(added=2, skipped=0, wrong_eans=1)
    assert second == ImportResult(added=1, skipped=2, wrong_eans=0)
    assert [*Product.objects.order_by("import_key").values_list("name", flat=True)] == [
        "Poprawiona przez człowieka",
        "Kamera ćwiczebna",
        "Nowy",
    ]
    assert Event.objects.filter(type="catalog.imported").count() == 2


def test_file_with_mistakes_adds_nothing_and_names_every_row() -> None:
    with pytest.raises(InvalidImportError) as caught:
        read(
            ROUTER,
            replace(CAMERA, vat_rate="22"),
            replace(CAMERA, key=" "),
            replace(CAMERA, name=" "),
            ROUTER,
            replace(CAMERA, parameters=(Parameter("Cena zakupu netto", "100"),)),
            replace(CAMERA, parameters=(Parameter("Hurtownia", "x"),)),
        )

    assert caught.value.details == {
        "reasons": [
            "2:unknown_vat_rate",
            "3:key_missing",
            "4:catalog_name_missing",
            "5:repeated_key",
            "6:internal_parameter",
            "7:internal_parameter",
        ]
    }
    assert not Product.objects.exists()


def test_practice_price_list_is_marked_as_made_up(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apps.catalog.management.commands.seed_catalog.is_local_work", lambda: True)
    staff(seed_demo.PEOPLE[Role.OWNER][0], role=Role.OWNER)

    call_command("seed_catalog")
    call_command("seed_catalog")

    assert ServiceItem.objects.count() == 7
    assert ServiceRate.objects.filter(is_example=True).count() == 7
    assert Product.objects.filter(ean_is_valid=False).count() == 1
    assert BundleItem.objects.count() == 2


@override_settings(DEBUG=False)
def test_practice_price_list_never_reaches_a_server() -> None:
    staff(seed_demo.PEOPLE[Role.OWNER][0], role=Role.OWNER)

    with pytest.raises(CommandError):
        call_command("seed_catalog")
    assert not ServiceItem.objects.exists()
