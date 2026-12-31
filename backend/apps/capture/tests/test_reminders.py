"""An unfinished draft comes back the same day, once (docs/06 §4)."""

from dataclasses import replace
from datetime import datetime, time, timedelta
from functools import partial
from unittest.mock import Mock
from uuid import UUID

import pytest
from celery.exceptions import SoftTimeLimitExceeded

from apps.capture.application import schedule
from apps.capture.application.commands import (
    change_draft,
    hand_over,
    reject_draft,
    remind,
    save_draft,
)
from apps.capture.application.dto import DraftData
from apps.capture.application.reminders import change_reminder_hour, reminder_hour_of
from apps.capture.application.schedule import remind_due
from apps.capture.domain.reminders import USUAL_HOUR, when_to_remind
from apps.capture.models import Draft
from apps.capture.permissions import CAPTURE_USE
from apps.capture.tasks import remind_about_drafts
from apps.capture.tests.builders import CAMERAS, draft_of
from core.actions.application.context import Context
from core.actions.registry import registry
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW
from core.calendar.business_calendar import COMPANY_ZONE
from core.calendar.clock import FixedClock
from core.events.application.deliveries import deliver_due
from core.events.models import Event
from core.notifications.models import Notification
from core.settings.application.company import company_calendar
from tests.company import as_, seller
from tests.parallel import at_the_same_moment

WAITS = replace(CAMERAS, waits_today=True)
OLA = "ola@example.test"


def at(day: int, hour: int, minute: int = 0) -> datetime:
    """January 2027: the 14th is a Thursday, the 16th a Saturday."""
    return datetime(2027, 1, day, hour, minute, tzinfo=COMPANY_ZONE)


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("written", "waits_today", "reminded"),
    [
        (at(14, 10), False, at(14, 16)),
        # After the hour there is no "same day" any more.
        (at(14, 16), False, at(15, 16)),
        (at(15, 18), False, at(18, 16)),
        # Whoever works on a Saturday hears about it on that Saturday.
        (at(16, 10), False, at(16, 16)),
        (at(14, 10), True, at(14, 11)),
        (at(14, 15, 30), True, at(14, 16)),
        (at(14, 18), True, at(14, 19)),
    ],
)
def test_reminder_comes_the_same_day_and_earlier_when_a_customer_waits(
    written: datetime, waits_today: bool, reminded: datetime
) -> None:
    calendar = company_calendar()

    assert when_to_remind(calendar, written, USUAL_HOUR, waits_today=waits_today) == reminded


def pass_time(moment: datetime) -> list[tuple[StaffUser, str]]:
    """What the schedule does, and then everybody's messages from the oldest."""
    clock = FixedClock(moment)
    remind_due(Context.for_schedule("capture.reminders", granted={CAPTURE_USE}, clock=clock))
    deliver_due(clock)
    return [(one.recipient, one.text) for one in Notification.objects.order_by("id")]


@pytest.mark.django_db
def test_holder_is_reminded_once_without_a_word_about_the_customer() -> None:
    anna = seller()
    draft = draft_of(anna)

    assert pass_time(at(14, 15, 59)) == []
    assert pass_time(at(14, 16)) == [(anna, "Masz szkic do dokończenia.")]
    assert len(pass_time(at(15, 16))) == 1
    assert Notification.objects.get().subject_id == draft.pk


@pytest.mark.django_db
def test_waiting_customer_is_named_as_urgent() -> None:
    anna = seller()
    draft_of(anna, WAITS)

    assert pass_time(at(14, 11)) == [(anna, "Klient czeka dziś: dokończ szkic.")]


@pytest.mark.django_db
def test_everybody_has_their_own_hour() -> None:
    anna = seller()
    assert reminder_hour_of(anna) == USUAL_HOUR

    change_reminder_hour(anna, time(12, 30))
    draft_of(anna)

    assert reminder_hour_of(anna) == time(12, 30)
    assert pass_time(at(14, 12, 29)) == []
    assert len(pass_time(at(14, 12, 30))) == 1


@pytest.mark.django_db
def test_whoever_takes_over_is_reminded_and_the_author_is_not() -> None:
    anna, ola = seller(), seller(email=OLA)
    change_reminder_hour(ola, time(14))
    draft = draft_of(anna)
    hand_over(as_(anna), draft_id=draft.pk, holder_id=ola.pk)

    [asked, reminded] = pass_time(at(14, 14))

    assert asked[0] == reminded[0] == ola
    assert len(pass_time(at(14, 16))) == 2


@pytest.mark.django_db
def test_customer_who_starts_to_wait_brings_the_reminder_closer() -> None:
    anna = seller()
    draft = draft_of(anna)

    change_draft(as_(anna), draft_id=draft.pk, version=1, draft=WAITS)

    assert len(pass_time(at(14, 11))) == 1


@pytest.mark.django_db
def test_other_changes_do_not_bring_a_reminder_back() -> None:
    anna = seller()
    draft = draft_of(anna)
    pass_time(at(14, 16))

    change_draft(as_(anna), draft_id=draft.pk, version=1, draft=DraftData(text="Dwie kamery"))

    assert len(pass_time(at(18, 16))) == 1


@pytest.mark.django_db
def test_waiting_customer_ticked_by_mistake_moves_no_reminder() -> None:
    anna = seller()
    draft = draft_of(anna, WAITS)

    change_draft(as_(anna), draft_id=draft.pk, version=1, draft=CAMERAS)

    assert pass_time(at(14, 11)) == [(anna, "Masz szkic do dokończenia.")]
    assert len(pass_time(at(18, 16))) == 1


@pytest.mark.django_db
def test_broken_draft_does_not_stop_the_reminders_of_others(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    anna = seller()
    broken, _ = draft_of(anna, WAITS), draft_of(anna)

    def remind_or_break(ctx: Context, *, draft_id: UUID) -> None:
        if draft_id == broken.pk:
            raise RuntimeError
        remind(ctx, draft_id=draft_id)

    monkeypatch.setattr(schedule, "remind", remind_or_break)

    assert len(pass_time(at(14, 16))) == 1


@pytest.mark.django_db
def test_too_long_round_is_really_stopped(monkeypatch: pytest.MonkeyPatch) -> None:
    draft_of(seller())

    monkeypatch.setattr(schedule, "remind", Mock(side_effect=SoftTimeLimitExceeded))

    with pytest.raises(SoftTimeLimitExceeded):
        pass_time(at(14, 16))


@pytest.mark.django_db
def test_draft_closed_before_the_message_reaches_the_person_reminds_nobody() -> None:
    anna = seller()
    draft = draft_of(anna)
    clock = FixedClock(at(14, 16))
    remind_due(Context.for_schedule("capture.reminders", granted={CAPTURE_USE}, clock=clock))
    reject_draft(as_(anna), draft_id=draft.pk, version=1, reason="Pomyłka")

    deliver_due(clock)

    assert not Notification.objects.exists()


def test_programs_only_remind_and_give_a_draft_back() -> None:
    """Its right is the one of the people, so no other action may forget `human_only`."""
    with_this_right = [one.info for one in registry if one.info.permission == CAPTURE_USE]
    open_to_programs = [info.name for info in with_this_right if not info.human_only]

    assert open_to_programs == ["capture.remind", "capture.reopen"]


@pytest.mark.django_db
def test_closed_draft_reminds_nobody() -> None:
    anna = seller()
    draft = draft_of(anna)
    reject_draft(as_(anna), draft_id=draft.pk, version=1, reason="Pomyłka")

    assert pass_time(at(14, 16)) == []
    assert not Event.objects.filter(type="draft.reminder_due").exists()


@pytest.mark.django_db
def test_draft_that_came_late_from_the_queue_is_reminded_from_today() -> None:
    draft_of(seller(), replace(CAMERAS, captured_at=NOW - timedelta(days=2)))

    assert pass_time(at(14, 15)) == []
    assert len(pass_time(at(14, 16))) == 1


@pytest.mark.django_db
def test_schedule_reminds_as_an_automation() -> None:
    draft = draft_of(seller())
    # why: the draft of the test comes from the future, and the task looks at the real clock.
    Draft.objects.update(remind_at="2026-01-01T00:00:00Z")

    remind_about_drafts()

    event = Event.objects.get(type="draft.reminder_due")
    assert (event.automation, event.subject_id) == ("capture.reminders", draft.pk)


@pytest.mark.django_db(transaction=True)
def test_two_workers_remind_once() -> None:
    saved = save_draft(as_(seller()), draft=CAMERAS)

    answers = at_the_same_moment(*[partial(pass_time, at(14, 16))] * 2)

    assert not [one for one in answers if isinstance(one, Exception)]

    assert Event.objects.filter(type="draft.reminder_due", subject_id=saved).count() == 1
