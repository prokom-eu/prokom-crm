from collections.abc import Callable
from pathlib import Path

import pytest

from prokom_agent.settings import InvalidSettingsError, read_settings

TOKEN = "example-token-of-one-computer"
GOOD = f'crm = "https://crm.example.test/"\ntoken = "{TOKEN}"\n'

type Write = Callable[[str], Path]


def test_settings_come_from_a_file(settings_file: Write) -> None:
    path = settings_file(GOOD)

    settings = read_settings(path)

    assert settings.crm.url == "https://crm.example.test"
    assert settings.crm.token == TOKEN
    assert settings.data == path.parent / "data"


@pytest.mark.parametrize(
    "address",
    [
        "http://crm.example.test",
        "crm.example.test",
        "https://",
        "https://user:secret@crm.example.test",  # pragma: allowlist secret
        f"https://crm.example.test:{TOKEN}",
        "https://:secret@crm.example.test",  # pragma: allowlist secret
        "https://[abc",
        "https://crm.example.test\\n",
        "https://crm.example.test/other",
        "https://crm.example.test/?a=b",
    ],
)
def test_only_the_address_of_a_server_with_https(settings_file: Write, address: str) -> None:
    with pytest.raises(InvalidSettingsError, match="crm") as refused:
        read_settings(settings_file(f'crm = "{address}"\ntoken = "{TOKEN}"'))

    assert TOKEN not in str(refused.value)
    assert "secret" not in str(refused.value)


@pytest.mark.parametrize(
    "text",
    [
        'crm = "https://crm.example.test"',
        f'crm = "https://crm.example.test"\ntoken = "{TOKEN} "',
        f'crm = "https://crm.example.test"\ntoken = {TOKEN}',
        GOOD + f'tokne = "{TOKEN}"',
        GOOD + "data = 7",
        "",
    ],
)
def test_wrong_settings_are_refused_without_repeating_the_token(
    settings_file: Write, text: str
) -> None:
    with pytest.raises(InvalidSettingsError) as refused:
        read_settings(settings_file(text))

    assert TOKEN not in str(refused.value)


def test_file_saved_by_notepad_is_fine(settings_file: Write) -> None:
    assert read_settings(settings_file("\ufeff" + GOOD)).crm.token == TOKEN


def test_missing_file_is_refused(tmp_path: Path) -> None:
    with pytest.raises(InvalidSettingsError):
        read_settings(tmp_path / "nothing.toml")
