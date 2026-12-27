"""Identifiers of records (ADR 0009) and references between modules (docs/03 §3)."""

import re
from dataclasses import dataclass
from uuid import UUID, uuid7

from core.domain.errors import DomainError

_KIND = re.compile(r"[a-z][a-z0-9_]{0,49}")


class InvalidObjectKindError(DomainError, code="invalid_object_kind"):
    """The kind of a referenced object is not a plain lowercase name."""


def new_id() -> UUID:
    """Primary key of a new record: sorts by creation time and is never reused.

    It reveals when the record was created, so it is never a secret or a token.
    """
    return uuid7()


@dataclass(frozen=True, slots=True)
class ObjectRef:
    """Points at a record of another module without a foreign key.

    `kind` is text, not an enum, because the core does not know which modules exist.
    """

    kind: str
    id: UUID

    def __post_init__(self) -> None:
        if not isinstance(self.id, UUID):
            raise TypeError(type(self.id))
        if not _KIND.fullmatch(self.kind):
            raise InvalidObjectKindError(kind=self.kind)
