import sys
from pathlib import Path

import pytest
from django.apps import apps


@pytest.mark.parametrize("module", ["commands", "reactions"])
def test_what_an_app_declares_is_known_from_the_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, module: str
) -> None:
    app = f"planted_{module}"
    planted = tmp_path / app / "application" / f"{module}.py"
    planted.parent.mkdir(parents=True)
    planted.touch()
    monkeypatch.syspath_prepend(tmp_path)

    apps.set_installed_apps([*(one.name for one in apps.get_app_configs()), app])
    apps.unset_installed_apps()

    assert f"{app}.application.{module}" in sys.modules
