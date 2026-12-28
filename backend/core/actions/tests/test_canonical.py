from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

import pytest

from core.actions.domain.canonical import UnsupportedInputError, canonical
from core.domain.money import Money

ID = UUID("01a2b979-029d-721a-87ac-bf0a4102df31")


class Channel(StrEnum):
    MAIL = "mail"


@dataclass(frozen=True)
class Percent:
    value: Decimal


@dataclass(frozen=True)
class Amount:
    value: Decimal


def test_the_same_input_gives_the_same_text_in_any_order() -> None:
    lines = (Money(Decimal("10.00")), None, date(2027, 1, 14))

    first = canonical({"id": ID, "channel": Channel.MAIL, "lines": lines})
    second = canonical({"lines": list(lines), "channel": Channel.MAIL, "id": ID})

    assert first == second


def test_order_of_names_inside_a_value_does_not_matter() -> None:
    first, second = {"opens": "09:00", "closes": None}, {"closes": None, "opens": "09:00"}

    assert canonical({"value": first}) == canonical({"value": second})


@pytest.mark.parametrize(
    ("one", "other"),
    [
        (Percent(Decimal(10)), Amount(Decimal(10))),
        (Decimal(10), "10"),
        (1, "1"),
        (None, ""),
        (["a", "b"], ["b", "a"]),
        (Channel.MAIL, "mail"),
        ({"opens": "09:00"}, {"opens": "08:00"}),
        ({"value": "1"}, Percent(Decimal(1))),
        (["Percent", {"value": ["Decimal", "1"]}], Percent(Decimal(1))),
        (["UUID", str(ID)], ID),
    ],
)
def test_other_input_gives_another_text(one: object, other: object) -> None:
    assert canonical({"value": one}) != canonical({"value": other})


@pytest.mark.parametrize("value", [1.5, object(), {1: "a"}, {1}])
def test_input_without_one_text_is_refused(value: object) -> None:
    with pytest.raises(UnsupportedInputError):
        canonical({"value": value})
