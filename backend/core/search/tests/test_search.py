"""One field of search over all modules, never showing what a person may not see (docs/05 §9)."""

from dataclasses import replace

import pytest
from django.core.management import call_command
from django.core.management.base import SystemCheckError
from django.db.models import QuerySet
from pytest_django import DjangoAssertNumQueries

from core.auth.models import RecoveryCode, StaffUser
from core.auth.tests.builders import staff
from core.command.registry import bar_commands
from core.domain.ids import ObjectRef
from core.files.registry import file_owners
from core.modules.tests.builders import register_examples, turn
from core.permissions.application.records import MissingRecordRuleError, record_rules
from core.permissions.roles import Role
from core.search.application import queries
from core.search.application.queries import (
    ForeignRecordsError,
    Hit,
    SourceCutsTooEarlyError,
    search,
)
from core.search.registry import DuplicateSourceError, SearchSource, search_sources

pytestmark = pytest.mark.django_db


def by_name(text: str) -> QuerySet[RecoveryCode]:
    """Forgets about rights on purpose: they are not the business of a source."""
    return RecoveryCode.objects.filter(code_hash__icontains=text).order_by("code_hash")


CUSTOMERS = SearchSource(
    kind="customer",
    model=RecoveryCode,
    module="customers",
    view="customers.view",
    find=by_name,
    title=lambda customer: customer.code_hash,
)


@pytest.fixture(autouse=True)
def source(monkeypatch: pytest.MonkeyPatch) -> None:
    """The core has nothing to search yet, so recovery codes play customers here."""
    register_examples(monkeypatch)
    monkeypatch.setattr(
        record_rules, "_rules", {RecoveryCode: lambda user, all_: all_.filter(user=user)}
    )
    # why: files of the apps would point at the modules and rules replaced above.
    monkeypatch.setattr(file_owners, "_owners", {})
    monkeypatch.setattr(search_sources, "_sources", {})
    monkeypatch.setattr(bar_commands, "_commands", {})
    monkeypatch.setattr(bar_commands, "customers", None)
    search_sources.register(CUSTOMERS)


@pytest.fixture
def anna() -> StaffUser:
    return staff()


def customer(user: StaffUser, name: str) -> RecoveryCode:
    return RecoveryCode.objects.create(user=user, code_hash=name)


def titles(user: StaffUser, text: str) -> list[str]:
    return [hit.title for hit in search(user, text)]


def test_hit_says_what_was_found_and_where_to_go(anna: StaffUser) -> None:
    found = customer(anna, "Rolety Testowe")
    customer(anna, "Alarmy Testowe")

    assert search(anna, "  rolety ") == [Hit(ObjectRef("customer", found.pk), "Rolety Testowe")]


def test_record_of_another_person_is_not_found(anna: StaffUser) -> None:
    customer(staff("piotr@example.test"), "Rolety Testowe")

    assert titles(anna, "rolety") == []


def test_person_without_the_right_finds_nothing(anna: StaffUser) -> None:
    customer(anna, "Rolety Testowe")
    StaffUser.objects.filter(pk=anna.pk).update(role=Role.SHOP)

    assert titles(StaffUser.objects.get(pk=anna.pk), "rolety") == []


def test_disabled_account_finds_nothing() -> None:
    former = staff(role=Role.OWNER, is_active=False)
    customer(former, "Rolety Testowe")

    assert titles(former, "rolety") == []


def test_module_that_is_off_is_not_searched(anna: StaffUser) -> None:
    customer(anna, "Rolety Testowe")

    turn("customers", on=False)

    assert titles(anna, "rolety") == []


@pytest.mark.parametrize("text", ["", " ", "r", " r "])
def test_too_short_text_does_not_bother_the_database(
    anna: StaffUser, text: str, django_assert_num_queries: DjangoAssertNumQueries
) -> None:
    customer(anna, "ro")

    with django_assert_num_queries(0):
        assert titles(anna, text) == []
    assert titles(anna, "ro") == ["ro"]


def test_each_source_gives_only_a_few_best_ones(
    anna: StaffUser, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(queries, "FROM_ONE_SOURCE", 2)
    for name in ("Rolety C", "Rolety A", "Rolety B"):
        customer(anna, name)

    assert titles(anna, "rolety") == ["Rolety A", "Rolety B"]


def test_source_without_a_rule_for_its_records_is_an_error(
    anna: StaffUser, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(record_rules, "_rules", {})

    with pytest.raises(MissingRecordRuleError):
        search(anna, "rolety")


@pytest.mark.parametrize("role", [Role.SALES, Role.OWNER])
def test_source_that_cuts_its_answer_before_the_rights_fails_at_once(
    monkeypatch: pytest.MonkeyPatch, role: Role
) -> None:
    """It would hide good hits behind records that this person may not see."""
    cutting = replace(CUSTOMERS, find=lambda text: by_name(text)[:5])
    monkeypatch.setattr(search_sources, "_sources", {"customer": cutting})

    with pytest.raises(SourceCutsTooEarlyError):
        search(staff(role=role), "rolety")


def test_source_with_records_of_another_kind_is_an_error(
    anna: StaffUser, monkeypatch: pytest.MonkeyPatch
) -> None:
    foreign = replace(CUSTOMERS, find=lambda _text: StaffUser.objects.all())
    monkeypatch.setattr(search_sources, "_sources", {"customer": foreign})

    with pytest.raises(ForeignRecordsError):
        search(anna, "rolety")


def test_every_source_answers_on_its_own(anna: StaffUser, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queries, "FROM_ONE_SOURCE", 2)
    search_sources.register(replace(CUSTOMERS, kind="note", module="diary", view="diary.view"))
    for name in ("Rolety A", "Rolety B", "Rolety C"):
        customer(anna, name)

    kinds = [hit.record.kind for hit in search(anna, "rolety")]
    turn("customers", on=False)
    without_customers = [hit.record.kind for hit in search(anna, "rolety")]

    assert kinds == ["customer", "customer", "note", "note"]
    assert without_customers == ["note", "note"]


@pytest.mark.parametrize("wrong", [{"module": "custmers"}, {"view": "customers.veiw"}])
def test_mistyped_name_stops_the_commands_of_the_project(
    monkeypatch: pytest.MonkeyPatch, wrong: dict[str, str]
) -> None:
    call_command("check", tags=["security"])

    monkeypatch.setattr(search_sources, "_sources", {"customer": replace(CUSTOMERS, **wrong)})  # type: ignore[arg-type]  # why: only names of text fields

    with pytest.raises(SystemCheckError, match=r"core_search\.E001"):
        call_command("check", tags=["security"])


def test_two_sources_cannot_share_a_kind() -> None:
    search_sources.register(CUSTOMERS)

    with pytest.raises(DuplicateSourceError):
        search_sources.register(
            SearchSource(
                kind="customer",
                model=RecoveryCode,
                module="trial",
                view="customers.view",
                find=by_name,
                title=str,
            )
        )
