import pytest

from core.auth.application.recovery_codes import recovery_code_matches, replace_recovery_codes
from core.auth.models import RecoveryCode
from core.auth.tests.builders import CLOCK, staff

pytestmark = pytest.mark.django_db


def test_recovery_code_works_once() -> None:
    user = staff()
    codes = replace_recovery_codes(user, clock=CLOCK)

    assert len(set(codes)) == 10
    assert recovery_code_matches(user, codes[3], clock=CLOCK)
    assert not recovery_code_matches(user, codes[3], clock=CLOCK)
    assert recovery_code_matches(user, codes[4], clock=CLOCK)


def test_code_may_be_typed_without_dashes_and_in_lower_case() -> None:
    user = staff()
    codes = replace_recovery_codes(user, clock=CLOCK)

    assert recovery_code_matches(user, codes[0].replace("-", " ").lower(), clock=CLOCK)


def test_new_codes_cancel_the_old_ones() -> None:
    user = staff()
    old = replace_recovery_codes(user, clock=CLOCK)

    replace_recovery_codes(user, clock=CLOCK)

    assert not recovery_code_matches(user, old[0], clock=CLOCK)


def test_code_of_another_person_is_refused() -> None:
    codes = replace_recovery_codes(staff(), clock=CLOCK)

    assert not recovery_code_matches(staff("piotr@example.test"), codes[0], clock=CLOCK)


def test_database_keeps_only_hashes() -> None:
    codes = replace_recovery_codes(staff(), clock=CLOCK)

    stored = RecoveryCode.objects.values_list("code_hash", flat=True)
    assert all(value.startswith("argon2$argon2id$") for value in stored)
    assert not set(codes) & set(stored)
