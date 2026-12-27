"""What a thief of the database would have to break (docs/21 §2, step 0.3)."""

from types import ModuleType

import pytest
from django.contrib.auth.hashers import identify_hasher, make_password
from django.test import override_settings


def test_production_stores_passwords_with_costly_argon2id(prod: ModuleType) -> None:
    with override_settings(PASSWORD_HASHERS=prod.PASSWORD_HASHERS):
        stored = make_password("Zielona-Herbata-17")
        cost = identify_hasher(stored).decode(stored)

    assert cost["variety"] == "argon2id"
    # OWASP: at least 19 MiB of memory and two passes.
    assert cost["memory_cost"] >= 19 * 1024
    assert cost["time_cost"] >= 2


def test_production_asks_the_real_list_of_breached_passwords(prod: ModuleType) -> None:
    assert prod.BREACH_CHECK_ADAPTER.endswith(".PwnedPasswords")


@pytest.mark.parametrize("name", ["MinimumLength", "CommonPassword", "UserAttributeSimilarity"])
def test_production_keeps_every_password_rule(prod: ModuleType, name: str) -> None:
    rules = [rule["NAME"].rpartition(".")[2] for rule in prod.AUTH_PASSWORD_VALIDATORS]

    assert f"{name}Validator" in rules
