"""Settings of one installation, from a file outside the repository."""

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from prokom_agent.crm import CrmAddress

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
        given = tomllib.loads(path.read_text(encoding="utf-8"))
    except OSError, UnicodeDecodeError, tomllib.TOMLDecodeError:
        # why: `from None`, because the parser quotes the broken line.
        raise InvalidSettingsError("the file cannot be read") from None
    if unknown := given.keys() - {"crm", "token", "data"}:
        raise InvalidSettingsError(f"unknown: {len(unknown)}")
    return Settings(CrmAddress(_address(given), _token(given)), _folder(given, path))


def _address(given: dict[str, object]) -> str:
    url = given.get("crm")
    parts = urlsplit(url) if isinstance(url, str) else None
    if parts is None or parts.scheme != "https" or not parts.hostname:
        raise InvalidSettingsError("crm: an address that starts with https://")
    if parts.username or parts.path.strip("/") or parts.query or parts.fragment:
        raise InvalidSettingsError("crm: only the address of the server")
    return f"https://{parts.netloc}"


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
