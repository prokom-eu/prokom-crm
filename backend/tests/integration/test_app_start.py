import sys
from pathlib import Path

import pytest
from django.apps import apps


def test_actions_of_an_app_are_known_from_the_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    commands = tmp_path / "planted_app" / "application" / "commands.py"
    commands.parent.mkdir(parents=True)
    commands.touch()
    monkeypatch.syspath_prepend(tmp_path)

    apps.set_installed_apps([*(app.name for app in apps.get_app_configs()), "planted_app"])
    apps.unset_installed_apps()

    assert "planted_app.application.commands" in sys.modules
