"""One rule decides about a single record and about a list (docs/05 §2)."""

import pytest
from django.db.models import QuerySet

from core.auth.models import RecoveryCode, StaffUser
from core.auth.tests.builders import staff
from core.domain.ids import new_id
from core.permissions.application.records import (
    DuplicateRecordRuleError,
    MissingRecordRuleError,
    RecordDeniedError,
    get_visible,
    record_rules,
    require_object,
    visible,
)
from core.permissions.roles import Role

pytestmark = pytest.mark.django_db


def own_codes(user: StaffUser, codes: QuerySet[RecoveryCode]) -> QuerySet[RecoveryCode]:
    return codes.filter(user=user)


@pytest.fixture(autouse=True)
def rule(monkeypatch: pytest.MonkeyPatch) -> None:
    """The core has no records with owners yet, so recovery codes play that part here."""
    monkeypatch.setattr(record_rules, "_rules", {})
    record_rules.register(RecoveryCode, own_codes)


@pytest.fixture
def anna() -> StaffUser:
    return staff("anna@example.test")


@pytest.fixture
def foreign() -> RecoveryCode:
    return RecoveryCode.objects.create(user=staff("piotr@example.test"), code_hash="x")


@pytest.mark.usefixtures("foreign")
def test_list_hides_records_of_other_people(anna: StaffUser) -> None:
    own = RecoveryCode.objects.create(user=anna, code_hash="x")

    assert list(visible(anna, RecoveryCode.objects.all())) == [own]


def test_knowing_the_identifier_does_not_help(anna: StaffUser, foreign: RecoveryCode) -> None:
    with pytest.raises(RecordDeniedError):
        get_visible(anna, RecoveryCode.objects.all(), foreign.pk)
    with pytest.raises(RecordDeniedError):
        require_object(anna, foreign)


def test_refusal_does_not_tell_whether_the_record_exists(
    anna: StaffUser, foreign: RecoveryCode
) -> None:
    with pytest.raises(RecordDeniedError) as existing:
        get_visible(anna, RecoveryCode.objects.all(), foreign.pk)
    with pytest.raises(RecordDeniedError) as missing:
        get_visible(anna, RecoveryCode.objects.all(), new_id())

    assert existing.value.details == missing.value.details == {}


def test_own_record_is_available(anna: StaffUser) -> None:
    own = RecoveryCode.objects.create(user=anna, code_hash="x")

    assert get_visible(anna, RecoveryCode.objects.all(), own.pk) == own
    require_object(anna, own)


def test_query_narrowed_by_the_screen_stays_narrowed(anna: StaffUser) -> None:
    used = RecoveryCode.objects.create(user=anna, code_hash="used")
    unused = RecoveryCode.objects.create(user=anna, code_hash="unused")
    narrowed = RecoveryCode.objects.filter(code_hash="unused")

    assert list(visible(anna, narrowed)) == [unused]
    with pytest.raises(RecordDeniedError):
        get_visible(anna, narrowed, used.pk)


def test_second_rule_for_the_same_records_is_an_error() -> None:
    """It could quietly open what the first one closes."""
    record_rules.register(RecoveryCode, own_codes)

    with pytest.raises(DuplicateRecordRuleError):
        record_rules.register(RecoveryCode, lambda _user, codes: codes)


def test_owner_of_the_system_sees_every_record(foreign: RecoveryCode) -> None:
    owner = staff("szef@example.test", role=Role.OWNER)

    assert get_visible(owner, RecoveryCode.objects.all(), foreign.pk) == foreign


@pytest.mark.usefixtures("foreign")
@pytest.mark.parametrize("role", list(Role))
def test_disabled_account_sees_nothing(role: Role) -> None:
    user = staff(role=role, is_active=False)

    assert not visible(user, RecoveryCode.objects.all()).exists()


@pytest.mark.parametrize("role", [Role.SALES, Role.OWNER])
def test_records_without_a_rule_are_closed(role: Role) -> None:
    """A forgotten rule must stop the work, not open the table."""
    with pytest.raises(MissingRecordRuleError):
        visible(staff(role=role), StaffUser.objects.all())
