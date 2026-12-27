"""Permissions of the whole system. Every app registers its own when it starts (docs/05 §2)."""

import re
from collections.abc import Iterator, Set
from dataclasses import dataclass

from core.permissions.roles import Role
from core.permissions.switches import KINDS_WITH_TARGET, SwitchKind

_CODE = re.compile(r"[a-z][a-z_]*\.[a-z][a-z_]*")


class InvalidPermissionError(ValueError):
    pass


class DuplicatePermissionError(ValueError):
    pass


class UnknownPermissionError(LookupError):
    """A mistyped code. It is never treated as a permission somebody has."""


@dataclass(frozen=True, slots=True)
class Permission:
    """The owner of the system has every permission, so `roles` name only the others."""

    code: str
    description: str
    roles: Set[Role]
    # The switch of a person that decides instead of the role, when it is set.
    switch: SwitchKind | None = None

    def __post_init__(self) -> None:
        if not _CODE.fullmatch(self.code) or self.switch in KINDS_WITH_TARGET:
            raise InvalidPermissionError(self.code, self.switch)


class PermissionRegistry:
    def __init__(self) -> None:
        self._permissions: dict[str, Permission] = {}

    def register(self, permission: Permission) -> None:
        # why: Django may start an app twice (tests with other settings); the same entry is fine.
        if self._permissions.get(permission.code, permission) != permission:
            raise DuplicatePermissionError(permission.code)
        self._permissions[permission.code] = permission

    def get(self, code: str) -> Permission:
        try:
            return self._permissions[code]
        except KeyError as error:
            raise UnknownPermissionError(code) from error

    def __contains__(self, code: object) -> bool:
        return code in self._permissions

    def __iter__(self) -> Iterator[Permission]:
        return iter(self._permissions.values())


registry = PermissionRegistry()

ACCESS_MANAGE = "access.manage"


def register_core_permissions() -> None:
    registry.register(Permission(ACCESS_MANAGE, "Konta pracowników i ich dostęp", frozenset()))
