"""Settings of one installation, from a file outside the repository."""

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from prokom_agent.crm import CrmAddress

# A name or a number of the server, perhaps with a port, and nothing more.
_ADDRESS = re.compile(r"(https://[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?(?::\d{1,5})?)/?")
_TOKEN = re.compile(r"[A-Za-z0-9_-]{20,200}")


class InvalidSettingsError(Exception):
    """The message names the setting and never repeats its value: it may be the token."""


@dataclass(frozen=True, slots=True)
class Settings:
    crm: CrmAddress
    # Folder with the memory of the program; it holds what waits to be sent.
    data: Path


def read_settings(path: Path) -> Settings:
    try:
        # why: `sig`, because Notepad may put a mark at the start of the file.
        given = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except OSError, UnicodeDecodeError, tomllib.TOMLDecodeError:
        # why: `from None`, because the parser quotes the broken line.
        raise InvalidSettingsError("the file cannot be read") from None
    if unknown := given.keys() - {"crm", "token", "data"}:
        raise InvalidSettingsError(f"unknown: {len(unknown)}")
    return Settings(CrmAddress(_address(given), _token(given)), _folder(given, path))


def _address(given: dict[str, object]) -> str:
    url = given.get("crm")
    address = _ADDRESS.fullmatch(url) if isinstance(url, str) else None
    if address is None:
        raise InvalidSettingsError("crm: only https:// and the name of the server")
    return address[1]


def _token(given: dict[str, object]) -> str:
    token = given.get("token")
    if not isinstance(token, str) or not _TOKEN.fullmatch(token):
        raise InvalidSettingsError("token")
    return token


def _folder(given: dict[str, object], settings: Path) -> Path:
    data = given.get("data", "data")
    if not isinstance(data, str) or not data:
        raise InvalidSettingsError("data")
    # A relative folder is next to the settings, not where the program was started.
    return settings.parent / data
