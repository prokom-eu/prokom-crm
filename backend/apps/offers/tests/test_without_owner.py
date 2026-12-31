"""An offer that goes out without the owner of the company: KA 3 and 4 of step 1.15."""

from collections.abc import Iterator
from dataclasses import replace
from datetime import datetime, timedelta
from uuid import UUID

import pytest
import time_machine
from structlog.testing import capture_logs

from apps.offers.application import errors, schedule
from apps.offers.application.commands import (
    approve_and_send,
    ask_approval,
    hand_over,
    note_opening,
    note_unapproved_seen,
    remind_decision,
    send_unapproved,
    set_answer_due,
    set_deputy,
    start_version,
)
from apps.offers.application.queries import decided_by_deputies, sent_without_owner
from apps.offers.application.schedule import remind_due
from apps.offers.domain.approval import Decision, WithoutReason
from apps.offers.domain.countdown import Step
from apps.offers.domain.states import OfferKind, OfferState, OfferStateError
from apps.offers.models import Approval, Offer, UnapprovedSend
from apps.offers.tests.api import Panel
from apps.offers.tests.builders import (
    approved,
    card,
    offer,
    offer_in,
    saying,
    sent,
    typed,
    waiting,
    without_owner,
    write,
    written,
)
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW, staff
from core.calendar.clock import FixedClock
from core.domain.lines import BusinessLine
from core.events.domain.actor import Actor
from core.events.models import Event, EventDelivery
from core.notifications.models import Notification
from core.permissions.application.access import AccessDeniedError
from core.permissions.roles import Role
from core.settings.application.commands import change_setting
from tests.company import as_, boss, seller
from tests.events import deliver_twice
from tests.work import closed, led_by

pytestmark = pytest.mark.django_db
TOLD = "offers.tell_sent_without_owner"


@pytest.fixture(autouse=True)
def that_day() -> Iterator[None]:
    with time_machine.travel(NOW, tick=False):
        yield


def second_owner() -> StaffUser:
    """Whoever has the right today (docs/16, K22). Ask for them before `boss()`, which gives one."""
    boss()
    staff("drugi@example.test", role=Role.OWNER, full_name="Piotr Ćwiczebny")
    return StaffUser.objects.filter(role=Role.OWNER).exclude(pk=boss().pk).get()


def clock_says(moment: datetime) -> Context:
    return Context(
        actor=Actor.automated("offers.remind"),
        granted={"offers.edit"},
        clock=FixedClock(moment),
    )


def due_events() -> list[tuple[object, object]]:
    found = Event.objects.filter(type="offer.decision.due").order_by("id")
    return [(one.payload["data"]["step"], one.payload["data"]["count"]) for one in found]


def test_offer_goes_out_without_the_owner_who_learns_at_once() -> None:
    piotr, owner, known = second_owner(), boss(), waiting()

    send_unapproved(as_(piotr), offer_id=known.pk, version=3, reason=WithoutReason.NO_ANSWER)

    # In the same transaction: the record, the event and the order to tell the owner.
    record = UnapprovedSend.objects.get()
    assert (record.sent_by, record.sent_at, record.reason) == (piotr, NOW, "NO_ANSWER")
    event = Event.objects.get(type="offer.version.sent")
    assert event.payload["data"] == {
        "version": 1,
        "kind": "FULL",
        "approval": "WITHOUT",
        "reason": "NO_ANSWER",
    }
    assert EventDelivery.objects.filter(event=event, subscriber=TOLD).exists()
    shown = card(owner, known)
    assert shown.row.state is OfferState.SENT
    assert shown.approval is not None
    # Another kind of a decision and never an approval.
    assert shown.approval.decision is Decision.BYPASSED

    deliver_twice()

    told = Notification.objects.get(source=TOLD)
    assert (told.recipient, told.subject_id) == (owner, known.pk)
    assert told.text == (
        f"Oferta {known.number} wyszła bez Twojej zgody: {piotr.full_name}, "
        "14.01.2027, 10:00. Powód: Nie odbiera."
    )


def test_sending_that_fails_tells_nobody() -> None:
    known = waiting()
    Offer.objects.filter(pk=known.pk).update(customer_id=known.pk)

    with pytest.raises(errors.OfferCustomerChangedError):
        send_unapproved(as_(boss()), offer_id=known.pk, version=3, reason=WithoutReason.NO_ANSWER)

    assert not UnapprovedSend.objects.exists()
    assert not EventDelivery.objects.filter(subscriber=TOLD).exists()


def test_approved_offer_tells_nobody_that_it_went_without_the_owner() -> None:
    sent()

    deliver_twice()

    assert not Notification.objects.filter(source=TOLD).exists()


@pytest.mark.parametrize("words", ["", "   "])
def test_own_reason_needs_words_and_they_stay_with_the_offer(words: str) -> None:
    piotr, known = second_owner(), waiting()
    other = WithoutReason.OTHER
    with pytest.raises(errors.OfferReasonMissingError):
        send_unapproved(as_(piotr), offer_id=known.pk, version=3, reason=other, words=words)

    send_unapproved(
        as_(piotr), offer_id=known.pk, version=3, reason=other, words="Pan Jan wyjeżdża"
    )
    deliver_twice()

    shown = card(boss(), known).unapproved
    assert shown is not None
    assert shown.words == "Pan Jan wyjeżdża"
    assert "Jan" not in Notification.objects.get(source=TOLD).text
    assert "Jan" not in str(Event.objects.get(type="offer.version.sent").payload)


def test_api_asks_for_the_right_and_the_reason() -> None:
    owner, anna, known = Panel(second_owner()), seller(), waiting()
    address = f"/{known.pk}/sent-without-owner"

    refused = Panel(anna).ask("post", address, {"version": 3, "reason": "NO_ANSWER"}, key="k1")
    silent = owner.ask("post", address, {"version": 3}, key="k2")
    wrong = owner.ask("post", address, {"version": 3, "reason": "OTHER"}, key="k3")
    out = owner.ask("post", address, {"version": 3, "reason": "BY_PHONE"}, key="k4")

    assert [one.status_code for one in (refused, silent, wrong, out)] == [403, 400, 400, 200]
    assert wrong.json()["code"] == "offer_reason_missing"
    assert out.json()["unapproved"]["reason"] == "BY_PHONE"
    listed = Panel(boss()).read("/sent-without-owner").json()
    assert [one["offer"]["number"] for one in listed] == [known.number]


def test_seller_does_not_send_without_the_owner() -> None:
    with pytest.raises(AccessDeniedError):
        without_owner(sender=seller())


@pytest.mark.parametrize("prepared", [written, approved, sent])
def test_only_a_waiting_offer_goes_out_this_way(prepared: object) -> None:
    known = prepared()  # type: ignore[operator]  # why: one of three builders

    with pytest.raises(OfferStateError):
        send_unapproved(
            as_(boss()), offer_id=known.pk, version=known.version, reason=WithoutReason.NO_ANSWER
        )


def test_offer_stays_on_the_list_until_another_owner_marks_it() -> None:
    piotr = second_owner()
    known = without_owner(sender=piotr)
    assert [one.offer.id for one in sent_without_owner(boss())] == [known.pk]

    with pytest.raises(errors.OwnUnapprovedError):
        note_unapproved_seen(as_(piotr), offer_id=known.pk, number=1)
    start_version(as_(piotr), offer_id=known.pk, version=4)
    # The next version hides nothing: the first one is still at the customer.
    (listed,) = sent_without_owner(boss())
    assert listed.unapproved.number == 1
    note_unapproved_seen(as_(boss()), offer_id=known.pk, number=1)

    assert sent_without_owner(boss()) == []
    with pytest.raises(errors.UnapprovedSeenError):
        note_unapproved_seen(as_(boss()), offer_id=known.pk, number=1)


def test_time_only_reminds_and_never_sends() -> None:
    """KA 4. A decision that nobody has made stays with the owner, whatever the clock says."""
    known = waiting()
    known.refresh_from_db()
    # The promise of the line: an hour of work from ten o'clock.
    assert known.answer_due_at == datetime.fromisoformat("2027-01-14T11:00:00+01:00")

    for minute in (*range(0, 125, 5), 5 * 24 * 60):
        remind_due(clock_says(NOW + timedelta(minutes=minute)))

    known.refresh_from_db()
    assert (known.state, known.version) == (OfferState.WAITING, 3)
    assert not Event.objects.filter(type="offer.version.sent").exists()
    assert due_events()[:-1] == [
        ("HALF", 0),
        ("SOON", 0),
        ("LAST", 0),
        ("OVERDUE", 0),
        ("OVERDUE", 1),
        ("OVERDUE", 2),
    ]


def test_each_step_is_told_once() -> None:
    known = waiting()

    for _ in range(3):
        remind_due(clock_says(NOW + timedelta(minutes=46)))

    assert due_events() == [("SOON", 0)]
    shown = card(boss(), known).approval
    assert shown is not None
    assert shown.step is Step.SOON


def test_steps_that_have_passed_before_asking_come_in_the_first_message() -> None:
    known = written()
    Offer.objects.filter(pk=known.pk).update(answer_due_at=NOW + timedelta(minutes=10))

    ask_approval(as_(boss()), offer_id=known.pk, version=2)
    remind_due(clock_says(NOW + timedelta(minutes=1)))
    remind_due(clock_says(NOW + timedelta(minutes=5)))

    asked = Event.objects.get(type="offer.approval.asked")
    assert asked.payload["data"] == {"version": 1, "step": "SOON"}
    assert due_events() == [("LAST", 0)]


def test_minutes_come_from_the_settings() -> None:
    waiting()
    change_setting(as_(boss()), key="offers.decision_soon_minutes", value=20)

    remind_due(clock_says(NOW + timedelta(minutes=41)))

    assert due_events() == [("SOON", 0)]


def test_decided_offer_reminds_about_nothing() -> None:
    known = waiting()
    approve_and_send(as_(boss()), offer_id=known.pk, version=3)

    remind_due(clock_says(NOW + timedelta(days=1)))

    assert due_events() == []


def test_broken_offer_does_not_stop_the_others(monkeypatch: pytest.MonkeyPatch) -> None:
    waiting()
    second = waiting()
    seen: list[UUID] = []

    def broken_first(ctx: Context, *, offer_id: UUID) -> None:
        seen.append(offer_id)
        if len(seen) == 1:
            raise RuntimeError
        remind_decision(ctx, offer_id=offer_id)

    monkeypatch.setattr(schedule, "remind_decision", broken_first)
    remind_due(clock_says(NOW + timedelta(hours=1)))

    assert len(seen) == 2
    assert len(due_events()) == 1
    assert second.pk in seen


def test_customer_who_names_the_hour_moves_the_deadline() -> None:
    anna = seller()
    known = waiting(anna)
    hand_over(as_(boss()), offer_id=known.pk, person_id=anna.pk)
    remind_due(clock_says(NOW + timedelta(minutes=30)))
    evening = datetime.fromisoformat("2027-01-14T20:00:00+01:00")

    set_answer_due(as_(anna), offer_id=known.pk, answer_due_at=evening)
    remind_due(clock_says(NOW + timedelta(hours=1)))
    remind_due(clock_says(NOW + timedelta(hours=5)))

    row = card(anna, known).row
    # Not a save, so nobody who is just deciding gets a conflict.
    assert (row.answer_due_at, row.answer_due_is_exact, row.version) == (evening, True, 3)
    assert due_events() == [("HALF", 0), ("HALF", 0)]


def test_deadline_lies_ahead_and_belongs_to_a_full_offer() -> None:
    full, quick = offer(), offer(kind=OfferKind.QUICK)

    for known, moment in (
        (full, NOW),
        (full, NOW + timedelta(days=91)),
        (quick, NOW + timedelta(1)),
    ):
        with pytest.raises(errors.OfferAnswerDueError):
            set_answer_due(as_(boss()), offer_id=known.pk, answer_due_at=moment)
    with pytest.raises(errors.OfferFrozenError):
        set_answer_due(as_(boss()), offer_id=sent().pk, answer_due_at=NOW + timedelta(hours=1))


def test_deadline_comes_from_the_case_until_the_customer_has_an_answer() -> None:
    case = led_by(boss(), BusinessLine.BUSINESS)
    waits, quick = offer_in(case.pk), offer_in(case.pk, OfferKind.QUICK)
    assert (waits.answer_due_at, quick.answer_due_at) == (case.answer_by, None)
    write(boss(), waits, saying(typed(), valid_until=NOW.date() + timedelta(days=5)))
    ask_approval(as_(boss()), offer_id=waits.pk, version=2)
    approve_and_send(as_(boss()), offer_id=waits.pk, version=3)
    # The first promise of the case is still there: nobody has marked the case as answered.
    tomorrow = replace(as_(boss()), clock=FixedClock(NOW + timedelta(days=1)))

    start_version(tomorrow, offer_id=waits.pk, version=4)

    waits.refresh_from_db()
    # A new version is a new question.
    assert waits.answer_due_at == datetime.fromisoformat("2027-01-15T11:00:00+01:00")


def test_offer_of_a_closed_case_waits_in_silence() -> None:
    known = waiting()
    Offer.objects.filter(pk=known.pk).update(case_id=closed(boss()).pk)

    with capture_logs() as logged:
        remind_due(clock_says(NOW + timedelta(hours=1)))

    assert (due_events(), logged) == ([], [])
    with pytest.raises(errors.OfferCaseClosedError):
        remind_decision(clock_says(NOW + timedelta(hours=1)), offer_id=known.pk)


def test_offer_sent_without_a_decision_is_not_a_decision_of_the_deputy() -> None:
    """The owner reads about it on the list of those sent without them."""
    piotr = second_owner()
    set_deputy(as_(boss()), person_id=piotr.pk, last_day=NOW.date())

    without_owner(sender=piotr)

    assert decided_by_deputies(boss()) == []
    assert len(sent_without_owner(boss())) == 1


def test_team_sees_when_the_owner_has_opened_the_offer() -> None:
    anna = seller()
    known = waiting(anna)

    with pytest.raises(AccessDeniedError):
        note_opening(as_(anna), offer_id=known.pk)
    opened = Panel(boss()).ask("post", f"/{known.pk}/approval/opened")

    assert opened.status_code == 200
    shown = card(anna, known).approval
    assert shown is not None
    assert (shown.opened_by_name, shown.opened_at) == (boss().full_name, NOW)
    with pytest.raises(errors.OfferAlreadyOpenedError):
        note_opening(as_(boss()), offer_id=known.pk)


def test_shop_does_not_see_any_of_it() -> None:
    lada = Panel(staff("lada@example.test", role=Role.SHOP))

    assert lada.read("/sent-without-owner").status_code == 403


def test_question_keeps_one_answer() -> None:
    known = without_owner()

    assert Approval.objects.get(version__offer=known).decision == Decision.BYPASSED
