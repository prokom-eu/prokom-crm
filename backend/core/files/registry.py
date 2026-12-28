"""What a file may belong to. An app registers its records; a file of any other is closed."""

from collections.abc import Iterator
from dataclasses import dataclass

from django.db.models import Model

from core.dataclass.classes import DataClass


class DuplicateFileOwnerError(ValueError):
    pass


@dataclass(frozen=True, slots=True, kw_only=True)
class FileOwner:
    """`kind` is the one from `ObjectRef`. The rule of the record comes from `record_rules`."""

    kind: str
    model: type[Model]
    # Code of the module: its files disappear together with it.
    module: str
    # Permissions to look at the files and to add them.
    view: str
    change: str
    data_class: DataClass


class FileOwnerRegistry:
    def __init__(self) -> None:
        self._owners: dict[str, FileOwner] = {}

    def register(self, owner: FileOwner) -> None:
        # why: Django may start an app twice (tests with other settings); the same entry is fine.
        if self._owners.get(owner.kind, owner) != owner:
            raise DuplicateFileOwnerError(owner.kind)
        self._owners[owner.kind] = owner

    def __iter__(self) -> Iterator[FileOwner]:
        return iter(self._owners.values())

    def find(self, kind: str) -> FileOwner | None:
        return self._owners.get(kind)


file_owners = FileOwnerRegistry()
