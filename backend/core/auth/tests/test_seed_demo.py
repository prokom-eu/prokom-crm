import pytest
from django.core.management import CommandError, call_command
from django.db import connection
from django.test import override_settings

from core.auth.management.commands.seed_demo import PASSWORD
from core.auth.models import StaffUser
from core.auth.tests.browser import Browser
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


@override_settings(DEBUG=True)
def test_every_role_gets_a_practice_account_once() -> None:
    for _ in range(2):
        call_command("seed_demo")

    assert sorted(StaffUser.objects.values_list("role", flat=True)) == sorted(Role)
    owner = StaffUser.objects.get(role=Role.OWNER)
    assert Browser().give_password(owner, PASSWORD).json()["state"] == "enrollment"


@override_settings(DEBUG=True)
def test_development_settings_alone_are_not_enough(monkeypatch: pytest.MonkeyPatch) -> None:
    """On a server `manage.py` started without its settings runs with the development ones."""
    monkeypatch.setitem(connection.settings_dict, "HOST", "db.example.test")

    with pytest.raises(CommandError):
        call_command("seed_demo")

    assert not StaffUser.objects.exists()


@override_settings(DEBUG=True)
def test_tunnel_to_a_distant_database_is_not_local_work(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(connection.settings_dict, "HOST", "localhost")
    monkeypatch.setitem(connection.settings_dict, "PORT", 15432)

    with pytest.raises(CommandError):
        call_command("seed_demo")

    assert not StaffUser.objects.exists()


def test_practice_accounts_are_never_made_on_a_server() -> None:
    """Their password is public."""
    with pytest.raises(CommandError):
        call_command("seed_demo")

    assert not StaffUser.objects.exists()
