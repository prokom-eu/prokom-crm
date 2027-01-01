"""Rules of the company that change without a programmer (docs/05 §9). Code declares each one."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from core.domain.errors import DomainError

_KEY = re.compile(r"[a-z][a-z_]*\.[a-z][a-z_]*")


class InvalidSettingKeyError(ValueError):
    pass


class DuplicateSettingError(ValueError):
    pass


class UnknownSettingError(LookupError):
    """A mistyped key."""


class InvalidSettingError(DomainError, code="invalid_setting"):
    """The value does not fit the setting: a wrong type, or a number out of its limits."""


class StoredSettingError(RuntimeError):
    """The database holds a value that the present code refuses, e.g. after narrower limits.

    A mistake of the programmer and not of the person who asks, so it never becomes a 400.
    """


@dataclass(frozen=True, slots=True, kw_only=True)
class SettingKey[T]:
    key: str
    description: str
    # Valid until the first change. Changing it here would change the past, so after the first
    # deployment a new value goes through the action.
    start: T
    # Turns the stored JSON into the value, or raises InvalidSettingError.
    read: Callable[[object], T]

    def __post_init__(self) -> None:
        if not _KEY.fullmatch(self.key) or not self.description:
            raise InvalidSettingKeyError(self.key)


class SettingsRegistry:
    def __init__(self) -> None:
        self._keys: dict[str, SettingKey[Any]] = {}

    def register(self, setting: SettingKey[Any]) -> None:
        # why: Django may start an app twice (tests with other settings); the same entry is fine.
        if self._keys.get(setting.key, setting) is not setting:
            raise DuplicateSettingError(setting.key)
        self._keys[setting.key] = setting

    def get(self, key: str) -> SettingKey[Any]:
        try:
            return self._keys[key]
        except KeyError as error:
            raise UnknownSettingError(key) from error


settings_registry = SettingsRegistry()


def short_text(longest: int) -> Callable[[object], str]:
    def read(stored: object) -> str:
        if not isinstance(stored, str) or len(stored) > longest:
            raise InvalidSettingError(value=stored)
        return stored.strip()

    return read


def whole_number(lowest: int, highest: int) -> Callable[[object], int]:
    def read(stored: object) -> int:
        # why: `type`, because True is also an int.
        if type(stored) is not int or not lowest <= stored <= highest:
            raise InvalidSettingError(value=stored)
        return stored

    return read
