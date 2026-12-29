"""The starting catalog from a file (step 1.12, KA 4)."""

import json
from pathlib import Path
from typing import Any

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings

from apps.catalog.models import Product, Service, ServiceRate
from apps.catalog.tests.builders import EAN, boss
from core.auth.management.commands import seed_demo
from core.auth.tests.builders import staff
from core.events.models import Event
from core.permissions.application.access import AccessDeniedError
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db
ROUTER = {
    "key": "101",
    "name": "Router ćwiczebny",
    "ean": EAN,
    "brand": "Zmyślona",
    "parameters": {"Wi-Fi": 6},
}
CAMERA = {"key": "102", "name": "Kamera ćwiczebna", "ean": "123"}


def read(folder: Path, content: Any, *, email: str = "") -> None:
    file = folder / "katalog.json"
    file.write_text(content if isinstance(content, str) else json.dumps(content), "utf8")
    call_command("import_catalog", str(file), "--as", email or boss().email)


def test_same_file_twice_adds_the_products_once(tmp_path: Path) -> None:
    read(tmp_path, [ROUTER, CAMERA])
    Product.objects.filter(import_key="101").update(name="Poprawiona przez człowieka")

    read(tmp_path, [ROUTER, CAMERA, {"key": "103", "name": "Nowy"}])

    assert [*Product.objects.order_by("import_key").values_list("name", flat=True)] == [
        "Poprawiona przez człowieka",
        "Kamera ćwiczebna",
        "Nowy",
    ]
    assert [event.payload["data"] for event in Event.objects.order_by("id")] == [
        {"added": 2, "skipped": 0, "wrong_eans": 1},
        {"added": 1, "skipped": 2, "wrong_eans": 0},
    ]
    assert Product.objects.get(import_key="101").parameters == [["Wi-Fi", "6"]]


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        ([ROUTER, {"key": "9"}], "wiersz 2, key_or_name_missing"),
        ([ROUTER, {"key": " ", "name": "x"}], "wiersz 2, key_missing"),
        ([ROUTER, {**CAMERA, "vat_rate": "22"}], "wiersz 2, unknown_vat_rate"),
        ([ROUTER, {**CAMERA, "zakup": "10.00"}], "wiersz 2, unknown_field"),
        ([ROUTER, ROUTER], "repeated_key"),
        ({"products": []}, "not_a_list"),
        ("to nie jest JSON", "JSONDecodeError"),
    ],
)
def test_file_with_a_mistake_adds_nothing(tmp_path: Path, content: Any, reason: str) -> None:
    with pytest.raises(CommandError, match=reason):
        read(tmp_path, content)
    assert not Product.objects.exists()


def test_import_needs_a_known_person_with_the_right(tmp_path: Path) -> None:
    with pytest.raises(CommandError, match="Nie ma takiej osoby"):
        read(tmp_path, [ROUTER], email="nikt@example.test")
    with pytest.raises(AccessDeniedError):
        read(tmp_path, [ROUTER], email=staff(role=Role.SHOP).email)
    assert not Product.objects.exists()


def test_practice_price_list_is_marked_as_made_up(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apps.catalog.management.commands.seed_catalog.is_local_work", lambda: True)
    staff(seed_demo.PEOPLE[Role.OWNER][0], role=Role.OWNER)

    call_command("seed_catalog")
    call_command("seed_catalog")

    assert Service.objects.count() == 7
    assert not ServiceRate.objects.filter(is_example=False).exists()


@override_settings(DEBUG=False)
def test_practice_price_list_never_reaches_a_server() -> None:
    with pytest.raises(CommandError):
        call_command("seed_catalog")
