"""How secret a piece of data is (docs/05 §5)."""

from collections.abc import Iterable
from enum import StrEnum


class DataClass(StrEnum):
    """From the least to the most secret; the order matters."""

    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    NEVER_FOR_AI = "never_for_ai"


_ORDER = list(DataClass)


def highest(classes: Iterable[DataClass]) -> DataClass:
    return max(classes, key=_ORDER.index)
