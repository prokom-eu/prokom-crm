"""Fundament 4 (docs/05 §10): a field without a class of data never reaches an AI model."""

from collections.abc import Iterator
from typing import Any

import pytest
from django.db import models
from django.test.utils import isolate_apps

from core.dataclass.ai import fields_for_ai
from core.dataclass.classes import DataClass
from core.dataclass.fields import confidential, internal, never_for_ai, public
from core.events.models import Event

EVERYTHING_ALLOWED = {DataClass.PUBLIC, DataClass.INTERNAL, DataClass.CONFIDENTIAL}


@pytest.fixture
def product() -> Iterator[Any]:
    with isolate_apps("core.events"):

        class Product(models.Model):
            name = public(models.CharField(max_length=20))
            stage = internal(models.CharField(max_length=20))
            purchase_price = confidential(models.CharField(max_length=20))
            supplier_login = never_for_ai(models.CharField(max_length=20))
            forgotten = models.CharField(max_length=20)

            class Meta:
                app_label = "core_events"

        yield Product(
            name="Laptop",
            stage="nowy",
            purchase_price="1000.00",
            supplier_login="tajne",
            forgotten="x",
        )


@pytest.mark.parametrize(
    ("allowed", "expected"),
    [
        ({DataClass.PUBLIC}, {"name"}),
        ({DataClass.PUBLIC, DataClass.INTERNAL}, {"name", "stage"}),
        (EVERYTHING_ALLOWED, {"name", "stage", "purchase_price"}),
        (set(), set()),
    ],
)
def test_only_allowed_classes_leave(
    product: Any, allowed: set[DataClass], expected: set[str]
) -> None:
    assert fields_for_ai(product, allowed=allowed).keys() == expected


def test_value_goes_out_with_its_name(product: Any) -> None:
    assert fields_for_ai(product, allowed={DataClass.PUBLIC}) == {"name": "Laptop"}


@pytest.mark.parametrize(
    ("record_class", "expected"),
    [("internal", "example.thing.changed"), ("confidential", None), ("never_for_ai", None)],
)
def test_class_of_the_record_decides_about_all_its_fields(
    record_class: str, expected: str | None
) -> None:
    """Otherwise the type and the actor of an event would tell who tried to log in and when."""
    event = Event(type="example.thing.changed", data_class=record_class)

    sent = fields_for_ai(event, allowed={DataClass.PUBLIC, DataClass.INTERNAL})

    assert sent.get("type") == expected
    assert bool(sent) == bool(expected)
