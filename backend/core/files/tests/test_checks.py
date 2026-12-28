"""A mistake in a registration stops the start, instead of an error 500 at the first file."""

from dataclasses import replace

import pytest

from core.files.checks import owners_are_complete
from core.files.registry import DuplicateFileOwnerError, FileOwner, file_owners
from core.files.tests.builders import OWNER_KIND, register_file_owner
from core.permissions.application.records import record_rules


@pytest.fixture
def owner(monkeypatch: pytest.MonkeyPatch) -> FileOwner:
    register_file_owner(monkeypatch)
    found = file_owners.find(OWNER_KIND)
    assert found
    return found


@pytest.mark.usefixtures("owner")
def test_complete_registration_passes() -> None:
    assert owners_are_complete() == []


@pytest.mark.parametrize(
    "wrong", [{"module": "custmers"}, {"view": "customers.veiw"}, {"change": "x.y"}]
)
def test_mistyped_name_is_an_error(
    owner: FileOwner, monkeypatch: pytest.MonkeyPatch, wrong: dict[str, str]
) -> None:
    monkeypatch.setattr(file_owners, "_owners", {OWNER_KIND: replace(owner, **wrong)})  # type: ignore[arg-type]  # why: only names of text fields

    errors = owners_are_complete()

    assert [error.id for error in errors] == ["core_files.E002"]
    assert next(iter(wrong.values())) in errors[0].msg


@pytest.mark.usefixtures("owner")
def test_records_without_a_rule_are_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(record_rules, "_rules", {})

    assert [error.id for error in owners_are_complete()] == ["core_files.E002"]


def test_two_owners_cannot_share_a_kind(owner: FileOwner) -> None:
    with pytest.raises(DuplicateFileOwnerError):
        file_owners.register(replace(owner, module="trial"))
