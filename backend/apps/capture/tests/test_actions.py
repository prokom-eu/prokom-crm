"""A draft is saved at once and never disappears without a decision (docs/06 §4)."""

from dataclasses import replace
from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction

from apps.capture.application import errors
from apps.capture.application.commands import change_draft, hand_over, reject_draft, save_draft
from apps.capture.application.dto import DraftData
from apps.capture.domain.draft import DraftState
from apps.capture.models import Draft
from apps.capture.tests.builders import CAMERAS, draft_of
from core.actions.application.idempotency import KeyReusedError
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK, NOW, staff
from core.dataclass.classes import DataClass
from core.domain.clock import NaiveDatetimeError
from core.events.application.deliveries import deliver_due
from core.events.models import Event
from core.modules.tests.builders import turn
from core.notifications.models import Notification
from core.permissions.roles import Role
from tests.company import as_, boss, seller

pytestmark = pytest.mark.django_db
OLA = "ola@example.test"


def last_event(name: str) -> Event:
    return Event.objects.filter(type=name).latest("id")


def test_bare_phone_number_is_enough() -> None:
    anna = seller()

    draft = draft_of(anna, DraftData(phone="600 000 000"))

    assert (draft.phone, draft.text, draft.state) == ("600 000 000", "", DraftState.OPEN)
    assert draft.author == draft.holder == anna
    assert draft.data_class == DataClass.CONFIDENTIAL


def test_nothing_is_required_because_a_photo_may_come_after_the_draft() -> None:
    assert draft_of(seller(), DraftData()).pk


def test_number_that_nobody_can_call_is_saved_as_it_was_typed() -> None:
    assert draft_of(seller(), DraftData(phone="600 000")).phone == "600 000"


def test_the_same_identifier_from_the_phone_makes_one_draft() -> None:
    anna = seller()

    first = save_draft(as_(anna, "z-telefonu-1"), draft=CAMERAS)
    second = save_draft(as_(anna, "z-telefonu-1"), draft=CAMERAS)

    assert first == second
    assert Draft.objects.count() == 1


def test_the_same_identifier_with_another_text_is_refused_and_not_lost_in_silence() -> None:
    anna = seller()
    save_draft(as_(anna, "z-telefonu-1"), draft=CAMERAS)

    with pytest.raises(KeyReusedError):
        save_draft(as_(anna, "z-telefonu-1"), draft=DraftData(text="Co innego"))


def test_draft_from_the_queue_remembers_when_it_was_written() -> None:
    written = NOW - timedelta(days=60)

    draft = draft_of(seller(), replace(CAMERAS, captured_at=written))

    assert (draft.captured_at, draft.saved_at) == (written, NOW)


@pytest.mark.parametrize("wrong", [NOW + timedelta(hours=1), NOW - timedelta(days=60, seconds=1)])
def test_clock_of_the_phone_that_is_wrong_does_not_stop_the_draft(wrong: object) -> None:
    draft = draft_of(seller(), replace(CAMERAS, captured_at=wrong))  # type: ignore[arg-type]  # why: moments given by the test

    assert draft.captured_at == NOW


def test_moment_without_a_zone_is_refused() -> None:
    with pytest.raises(NaiveDatetimeError):
        draft_of(seller(), replace(CAMERAS, captured_at=NOW.replace(tzinfo=None)))


def test_text_too_long_is_refused() -> None:
    with pytest.raises(errors.DraftTooLongError):
        draft_of(seller(), DraftData(text="x" * 5001))


def test_log_says_that_a_draft_was_saved_and_not_what_is_in_it() -> None:
    draft = draft_of(seller())

    event = last_event("draft.saved")
    assert event.subject_id == draft.pk
    assert "pensjonat" not in str(event.payload)
    assert "600 000" not in str(event.payload)


def test_change_keeps_the_version_and_names_the_fields() -> None:
    anna = seller()
    draft = draft_of(anna)

    change_draft(as_(anna), draft_id=draft.pk, version=1, draft=replace(CAMERAS, waits_today=True))

    draft.refresh_from_db()
    assert (draft.version, draft.waits_today, draft.text) == (2, True, CAMERAS.text)
    assert last_event("draft.changed").payload["data"] == {"fields": ["waits_today"]}


def test_change_does_not_move_the_moment_of_writing() -> None:
    anna = seller()
    draft = draft_of(anna, replace(CAMERAS, captured_at=NOW - timedelta(days=2)))

    change_draft(as_(anna), draft_id=draft.pk, version=1, draft=DraftData(text="Dwie kamery"))

    draft.refresh_from_db()
    assert draft.captured_at == NOW - timedelta(days=2)


def test_change_of_an_old_version_or_of_nothing_is_refused() -> None:
    anna = seller()
    draft = draft_of(anna)

    with pytest.raises(errors.DraftChangedError):
        change_draft(as_(anna), draft_id=draft.pk, version=2, draft=DraftData())
    with pytest.raises(errors.DraftUnchangedError):
        change_draft(as_(anna), draft_id=draft.pk, version=1, draft=CAMERAS)


def test_somebody_else_finishes_and_hears_about_it() -> None:
    anna, ola = seller(), seller(email=OLA)
    draft = draft_of(anna)

    hand_over(as_(anna), draft_id=draft.pk, holder_id=ola.pk)
    deliver_due(CLOCK)

    draft.refresh_from_db()
    message = Notification.objects.get()
    assert (draft.holder, draft.author) == (ola, anna)
    assert (message.recipient, message.subject_id) == (ola, draft.pk)
    assert message.text == f"{anna.full_name} prosi Cię o dokończenie szkicu."


def test_whoever_takes_the_draft_back_gets_no_message() -> None:
    anna, ola = seller(), seller(email=OLA)
    draft = draft_of(anna)
    hand_over(as_(anna), draft_id=draft.pk, holder_id=ola.pk)
    deliver_due(CLOCK)

    hand_over(as_(anna), draft_id=draft.pk, holder_id=anna.pk)
    deliver_due(CLOCK)

    assert Notification.objects.count() == 1


def test_nobody_is_asked_to_finish_a_draft_that_went_further_in_the_meantime() -> None:
    anna, ola = seller(), seller(email=OLA)
    draft = draft_of(anna)
    hand_over(as_(anna), draft_id=draft.pk, holder_id=ola.pk)
    reject_draft(as_(anna), draft_id=draft.pk, version=2, reason="Pomyłka")

    deliver_due(CLOCK)

    assert not Notification.objects.exists()


def test_owner_of_the_system_moves_a_draft_of_somebody_who_has_left() -> None:
    anna, ola = seller(), seller(email=OLA)
    draft = draft_of(anna)
    StaffUser.objects.filter(pk=anna.pk).update(is_active=False)

    hand_over(as_(boss()), draft_id=draft.pk, holder_id=ola.pk)

    draft.refresh_from_db()
    assert draft.holder == ola


def test_draft_goes_only_to_somebody_who_can_finish_it() -> None:
    anna = seller()
    draft = draft_of(anna)
    without_capture = seller(email="bez-modulu@example.test")
    turn("capture", on=False, user=without_capture)

    for other in (
        staff("sklep@example.test", role=Role.SHOP),
        staff("byla@example.test", role=Role.SALES, is_active=False),
        staff("bez-linii@example.test", role=Role.SALES),
        without_capture,
    ):
        with pytest.raises(errors.HolderWithoutAccessError):
            hand_over(as_(anna), draft_id=draft.pk, holder_id=other.pk)
    with pytest.raises(errors.DraftUnchangedError):
        hand_over(as_(anna), draft_id=draft.pk, holder_id=anna.pk)


def test_rejecting_needs_a_reason_and_keeps_the_draft() -> None:
    anna = seller()
    draft = draft_of(anna)

    for empty in ("", "  ", "\u200b", "\u200b \u200b"):
        with pytest.raises(errors.ReasonMissingError):
            reject_draft(as_(anna), draft_id=draft.pk, version=1, reason=empty)
    reject_draft(as_(anna), draft_id=draft.pk, version=1, reason=" To  pomyłka ")

    draft.refresh_from_db()
    assert (draft.state, draft.reason) == (DraftState.REJECTED, "To pomyłka")
    assert (draft.closed_by, draft.closed_at) == (anna, NOW)
    assert "pomyłka" not in str(last_event("draft.rejected").payload)


def test_draft_that_somebody_has_just_completed_is_not_rejected_by_an_old_screen() -> None:
    anna = seller()
    draft = draft_of(anna)
    change_draft(as_(anna), draft_id=draft.pk, version=1, draft=DraftData(text="Dziesięć kamer"))

    with pytest.raises(errors.DraftChangedError):
        reject_draft(as_(anna), draft_id=draft.pk, version=1, reason="Pomyłka")


def test_nobody_changes_a_draft_that_is_closed() -> None:
    anna, ola = seller(), seller(email=OLA)
    draft = draft_of(anna)
    reject_draft(as_(anna), draft_id=draft.pk, version=1, reason="Pomyłka")

    with pytest.raises(errors.DraftClosedError):
        change_draft(as_(anna), draft_id=draft.pk, version=2, draft=DraftData())
    with pytest.raises(errors.DraftClosedError):
        hand_over(as_(anna), draft_id=draft.pk, holder_id=ola.pk)
    with pytest.raises(errors.DraftClosedError):
        reject_draft(as_(anna), draft_id=draft.pk, version=1, reason="Jeszcze raz")


@pytest.mark.parametrize(
    "broken",
    [
        {"state": DraftState.REJECTED},
        {"state": DraftState.REJECTED, "closed_at": NOW, "reason": ""},
        {"closed_at": NOW},
        {"reason": "Pomyłka"},
    ],
)
def test_database_itself_keeps_a_closed_draft_whole(broken: dict[str, object]) -> None:
    draft = draft_of(boss())
    if "closed_at" in broken:
        broken["closed_by"] = boss()

    with pytest.raises(IntegrityError), transaction.atomic():
        Draft.objects.filter(pk=draft.pk).update(**broken)
