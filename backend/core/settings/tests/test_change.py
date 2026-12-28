"""KA3 of step 0.5: a change is a new entry with a date, and the past keeps its value."""

from dataclasses import replace
from datetime import datetime, timedelta

import pytest
from django.db import IntegrityError, transaction

from core.actions.application.context import Context
from core.actions.domain.canonical import UnsupportedInputError
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK, NOW, staff
from core.calendar.clock import FixedClock
from core.domain.clock import NaiveDatetimeError
from core.domain.ids import new_id
from core.events.models import Event
from core.permissions.roles import Role
from core.settings.application.commands import change_setting
from core.settings.application.queries import current, value_at
from core.settings.models import Setting
from core.settings.registry import (
    InvalidSettingError,
    StoredSettingError,
    UnknownSettingError,
    settings_registry,
    whole_number,
)
from core.settings.tests.builders import OFFER_DAYS

pytestmark = pytest.mark.django_db
DAY = timedelta(days=1)


@pytest.fixture(autouse=True)
def example_setting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings_registry, "_keys", dict(settings_registry._keys))
    settings_registry.register(OFFER_DAYS)


@pytest.fixture
def owner() -> StaffUser:
    return staff("szef@example.test", role=Role.OWNER)


def change(owner: StaffUser, value: object, *, at: datetime = NOW, key: str = "") -> object:
    ctx = Context.for_person(owner, clock=FixedClock(at), idempotency_key=key or str(new_id()))
    return change_setting(ctx, key=OFFER_DAYS.key, value=value)


def test_without_any_change_the_value_from_the_code_is_valid() -> None:
    assert current(OFFER_DAYS) == 14
    assert value_at(OFFER_DAYS, NOW - 1000 * DAY) == 14


def test_past_keeps_the_value_that_was_valid_then(owner: StaffUser) -> None:
    change(owner, 21, at=NOW)
    change(owner, 30, at=NOW + 10 * DAY)

    second = timedelta(seconds=1)
    moments = [NOW - second, NOW, NOW + 10 * DAY - second, NOW + 10 * DAY, NOW + 99 * DAY]
    assert [value_at(OFFER_DAYS, moment) for moment in moments] == [14, 21, 21, 30, 30]
    assert current(OFFER_DAYS) == 30


def test_change_adds_an_entry_and_only_closes_the_previous_one(owner: StaffUser) -> None:
    change(owner, 21, at=NOW)
    change(owner, 30, at=NOW + DAY)

    entries = Setting.objects.order_by("valid_from").values_list(
        "value", "valid_from", "valid_to", "changed_by"
    )
    assert list(entries) == [
        (21, NOW, NOW + DAY, owner.pk),
        (30, NOW + DAY, None, owner.pk),
    ]


def test_two_changes_in_one_moment_leave_the_last_one(owner: StaffUser) -> None:
    change(owner, 21)
    change(owner, 30)

    assert current(OFFER_DAYS) == 30


def test_clock_that_went_back_does_not_break_the_history(owner: StaffUser) -> None:
    change(owner, 21, at=NOW)
    change(owner, 30, at=NOW - DAY)

    assert value_at(OFFER_DAYS, NOW - DAY) == 14
    assert value_at(OFFER_DAYS, NOW) == 30
    # The owner shortens the time of a session after an incident: it has to work at once.
    assert current(OFFER_DAYS) == 30


def test_second_click_changes_nothing(owner: StaffUser) -> None:
    first = change(owner, 21, key="click")

    assert change(owner, 21, key="click") == first
    assert Setting.objects.count() == 1


@pytest.mark.parametrize("value", [0, 366, -1, "14", True, None, [14]])
def test_wrong_value_is_refused_and_leaves_no_trace(owner: StaffUser, value: object) -> None:
    with pytest.raises(InvalidSettingError):
        change(owner, value)

    assert not Setting.objects.exists()
    assert not Event.objects.exists()


def test_number_with_a_fraction_is_refused_before_anything_happens(owner: StaffUser) -> None:
    """The digest of the input has no text for it, so an API has to refuse it earlier."""
    with pytest.raises(UnsupportedInputError):
        change(owner, 14.0)
    with pytest.raises(InvalidSettingError):
        OFFER_DAYS.read(14.0)


def test_moment_without_a_zone_is_refused() -> None:
    with pytest.raises(NaiveDatetimeError):
        value_at(OFFER_DAYS, datetime(2027, 1, 14))  # noqa: DTZ001 why: this is the mistake


def test_mistyped_key_is_refused(owner: StaffUser) -> None:
    ctx = Context.for_person(owner, clock=CLOCK, idempotency_key="k1")

    with pytest.raises(UnknownSettingError):
        change_setting(ctx, key="offers.vaild_days", value=21)


def test_log_names_the_setting_and_leaves_the_value_in_its_table(owner: StaffUser) -> None:
    entry = change(owner, 21)

    [event] = Event.objects.all()
    assert (event.type, event.subject_id) == ("setting.changed", entry)
    assert event.payload == {"data": {"key": OFFER_DAYS.key}}


def test_database_refuses_two_valid_values_and_a_period_that_ends_before_it_starts(
    owner: StaffUser,
) -> None:
    def add(**period: datetime) -> None:
        with transaction.atomic():
            Setting.objects.create(key=OFFER_DAYS.key, value=1, changed_by=owner, **period)

    add(valid_from=NOW)

    with pytest.raises(IntegrityError):
        add(valid_from=NOW + DAY)
    with pytest.raises(IntegrityError):
        add(valid_from=NOW, valid_to=NOW - DAY)


def test_stored_value_that_no_longer_fits_the_code_is_an_error_not_a_guess(
    owner: StaffUser,
) -> None:
    change(owner, 21)
    changed = replace(OFFER_DAYS, read=whole_number(1, 7))

    with pytest.raises(StoredSettingError, match=r"offers\.valid_days"):
        current(changed)
