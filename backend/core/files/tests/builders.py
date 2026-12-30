"""Files of a made-up owner: the core has no records with files yet, so recovery codes play it."""

import pytest

from core.auth.models import RecoveryCode, StaffUser
from core.dataclass.classes import DataClass
from core.files.registry import FileOwner, file_owners
from core.modules.tests.builders import register_examples
from core.permissions.application.records import record_rules
from core.permissions.registry import Permission, registry
from core.permissions.roles import Role

OWNER_KIND = "customer"


def register_file_owner(monkeypatch: pytest.MonkeyPatch, *, view: str = "customers.view") -> None:
    """People see their own "customers"; only sales may add to them."""
    register_examples(monkeypatch)
    registry.register(Permission("customers.change", "Zmiana klientów", {Role.SALES}))
    rules = dict(record_rules._rules)
    # why: assigned, not registered, because a test may call this once more.
    rules[RecoveryCode] = lambda user, all_: all_.filter(user=user)
    monkeypatch.setattr(record_rules, "_rules", rules)
    monkeypatch.setattr(file_owners, "_owners", {})
    file_owners.register(
        FileOwner(
            kind=OWNER_KIND,
            model=RecoveryCode,
            module="customers",
            view=view,
            change="customers.change",
            data_class=DataClass.CONFIDENTIAL,
        )
    )


def customer_of(user: StaffUser) -> RecoveryCode:
    return RecoveryCode.objects.create(user=user, code_hash="Firma Testowa")
