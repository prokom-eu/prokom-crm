"""Fundament 4 (docs/05 §10): a field without a class of data never reaches an AI model."""

from collections.abc import Iterator
from typing import Any

import pytest
from django.db import models
from django.test.utils import isolate_apps

from core.auth.models import StaffUser
from core.dataclass.ai import NeverForAiError, fields_for_ai
from core.dataclass.classes import DataClass
from core.dataclass.fields import confidential, internal, never_for_ai, public
from core.events.models import Event
from core.permissions.roles import Role

EVERYTHING_ALLOWED = {DataClass.PUBLIC, DataClass.INTERNAL, DataClass.CONFIDENTIAL}


@pytest.fixture
def product() -> Iterator[Any]:
    with isolate_apps("core.events"):

        class Product(models.Model):
            name = public(models.CharField(max_length=20))
            stage = internal(models.CharField(max_length=20))
            purchase_price = confidential(models.CharField(max_length=20))
            supplier_password = never_for_ai(models.CharField(max_length=20))
            forgotten = models.CharField(max_length=20)

            class Meta:
                app_label = "core_events"

        yield Product(
            name="Laptop",
            stage="nowy",
            purchase_price="1000.00",
            supplier_password="tajne",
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


def test_nobody_can_allow_what_is_never_for_ai(product: Any) -> None:
    with pytest.raises(NeverForAiError):
        fields_for_ai(product, allowed={*EVERYTHING_ALLOWED, DataClass.NEVER_FOR_AI})


def test_account_gives_away_nothing_that_opens_it() -> None:
    person = StaffUser(email="anna@example.test", full_name="Anna Testowa", role=Role.SALES)

    sent = fields_for_ai(person, allowed=EVERYTHING_ALLOWED)

    assert not {"password", "session_version", "last_login"} & sent.keys()


@pytest.mark.parametrize(
    ("record_class", "expected"),
    [("internal", "example.thing.changed"), ("confidential", None), ("never_for_ai", None)],
)
def test_record_with_its_own_class_goes_out_whole_or_not_at_all(
    record_class: str, expected: str | None
) -> None:
    """Otherwise the type and the actor of an event would tell who tried to log in and when."""
    event = Event(type="example.thing.changed", data_class=record_class)

    sent = fields_for_ai(event, allowed={DataClass.PUBLIC, DataClass.INTERNAL})

    assert sent.get("type") == expected
    assert bool(sent) == bool(expected)
