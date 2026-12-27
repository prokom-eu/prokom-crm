from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4

import pytest

from core.actions.domain.codec import UnstorableTypeError, dump, loader
from core.domain.money import Money


class Channel(StrEnum):
    MAIL = "mail"


@dataclass(frozen=True)
class Offer:
    id: UUID
    total: Money
    channel: Channel
    valid_until: date
    lines: tuple[Decimal, ...]
    note: str | None


OFFER = Offer(
    uuid4(), Money(Decimal("1849.00")), Channel.MAIL, date(2027, 1, 14), (Decimal("1.10"),), None
)


@pytest.mark.parametrize(
    ("kind", "value"),
    [
        (None, None),
        (bool, True),
        (int, 7),
        (Decimal, Decimal("10.00")),
        (datetime, datetime(2027, 1, 14, 9, 0, tzinfo=UTC)),
        (list[int], [1, 2]),
        (Decimal | None, Decimal("0.10")),
        (Offer, OFFER),
    ],
)
def test_result_comes_back_exactly_as_it_was(kind: Any, value: object) -> None:
    restored = loader(kind)(dump(value))

    assert restored == value
    assert repr(restored) == repr(value)


@pytest.mark.parametrize(
    "kind", [float, object, dict[str, int], int | str, tuple[int, str], set[int]]
)
def test_type_that_would_not_come_back_is_refused_at_once(kind: Any) -> None:
    with pytest.raises(UnstorableTypeError):
        loader(kind)


@pytest.mark.parametrize("value", [1.5, object(), {"a": 1}, {1}])
def test_value_that_cannot_be_stored_is_refused(value: object) -> None:
    with pytest.raises(UnstorableTypeError):
        dump(value)
