"""Who hears about an offer, and what the clock brings (KA 4 and 11 of step 1.15, docs/07 §3)."""

from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import datetime, timedelta
from uuid import UUID

import pytest
import time_machine
from structlog.testing import capture_logs

from apps.offers.application import errors, schedule
from apps.offers.application.commands import (
    approve_and_send,
    approve_offer,
    ask_approval,
    hand_over,
    mark_sent,
    remind_ending,
    return_offer,
    send_unapproved,
    set_deputy,
    start_version,
    take_offer,
)
from apps.offers.application.schedule import remind_due, watch_validity
from apps.offers.domain.approval import WithoutReason
from apps.offers.domain.states import OfferState
from apps.offers.models import Offer
from apps.offers.permissions import OFFERS_SEND_UNAPPROVED
from apps.offers.tests.builders import (
    approved,
    card,
    ending,
    free_offer,
    offer,
    outdated,
    saying,
    sent,
    sent_days_ago,
    typed,
    waiting,
    write,
)
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW, staff
from core.calendar.clock import FixedClock
from core.domain.lines import BusinessLine
from core.events.domain.actor import Actor
from core.events.models import Event
from core.notifications.models import Notification
from core.permissions.application import access
from core.permissions.registry import registry as permissions
from core.permissions.roles import Role
from tests.company import as_, boss, seller
from tests.events import deliver_twice
from tests.goods import TODAY
from tests.work import closed

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def that_day() -> Iterator[None]:
    with time_machine.travel(NOW, tick=False):
        yield


def clock_says(**later: int) -> Context:
    return Context(
        actor=Actor.automated("offers.reminders"),
        granted={"offers.edit"},
        clock=FixedClock(NOW + timedelta(**later)),
    )


def of_anna(anna: StaffUser, known: Offer) -> Offer:
    """She leads it, as after "Biorę"."""
    hand_over(as_(boss()), offer_id=known.pk, person_id=anna.pk)
    return known


def heard(source: str) -> set[tuple[str, str]]:
    found = Notification.objects.filter(source=f"offers.{source}").select_related("recipient")
    said = [(one.recipient.email, one.text) for one in found]
    # Delivered twice, and everybody reads it once.
    assert len(said) == len(set(said))
    return set(said)


OWNER, ANNA = "wlasciciel@example.test", "anna@example.test"


def test_owner_learns_at_once_what_waits_and_until_when() -> None:
    known = of_anna(anna := seller(), offer())
    write(anna, known, saying(typed()))
    ask_approval(as_(anna), offer_id=known.pk, version=2)

    deliver_twice()

    assert heard("tell_about_decision") == {
        (OWNER, f"Oferta {known.number} czeka na Twoją decyzję. Klient czeka do 11:00.")
    }


def test_deputy_is_told_too_and_only_for_offers_of_their_line() -> None:
    anna, shop = seller(), seller(BusinessLine.SHOPS, email="sklep@example.test")
    set_deputy(as_(boss()), person_id=shop.pk, last_day=TODAY)
    waiting()
    deliver_twice()
    assert {who for who, _text in heard("tell_about_decision")} == set()

    set_deputy(as_(boss()), person_id=anna.pk, last_day=TODAY)
    known = waiting()
    deliver_twice()

    # The owner asked, so only the deputy hears about it.
    assert {who for who, _text in heard("tell_about_decision")} == {ANNA}
    assert any(known.number in text for _who, text in heard("tell_about_decision"))


def give_right_without_owner(monkeypatch: pytest.MonkeyPatch, person: StaffUser) -> None:
    """Nobody but an owner has this right yet (docs/16, K22), so the test gives it away."""
    real = access._is_granted

    def granted(user: StaffUser, permission: object, switches: object) -> bool:
        if user == person and permission == permissions.get(OFFERS_SEND_UNAPPROVED):
            return True
        return real(user, permission, switches)  # type: ignore[arg-type]  # why: passed on as given

    monkeypatch.setattr(access, "_is_granted", granted)


@pytest.mark.parametrize(
    ("minutes", "owner_reads", "anna_reads"),
    [
        (30, "Minęła połowa czasu na decyzję o ofercie {}.", None),
        (
            45,
            "Pilne: oferta {} czeka na Twoją decyzję.",
            "Czas się kończy, szef jeszcze nie zdecydował o ofercie {}.",
        ),
        (
            55,
            "Oferta {} może zaraz wyjść bez Ciebie.",
            "Szef nie zdążył. Ofertę {} możesz wysłać bez niego.",
        ),
        # The round that would have said it five minutes before has not come.
        (
            60,
            "Po terminie: oferta {} nadal czeka na Twoją decyzję.",
            "Termin minął, a szef nie zdecydował. Ofertę {} możesz wysłać bez niego.",
        ),
    ],
)
def test_each_step_has_its_words_for_both_sides(
    monkeypatch: pytest.MonkeyPatch, minutes: int, owner_reads: str, anna_reads: str | None
) -> None:
    known, anna = waiting(), seller()
    give_right_without_owner(monkeypatch, anna)
    deliver_twice()
    Notification.objects.all().delete()

    remind_due(clock_says(minutes=minutes))
    deliver_twice(clock=clock_says(minutes=minutes).clock)

    expected = {(OWNER, owner_reads)} | ({(ANNA, anna_reads)} if anna_reads else set())
    until = " Klient czeka do 11:00."
    assert heard("tell_about_decision") == {
        (who, text.format(known.number) + until) for who, text in expected
    }


def test_right_to_send_without_the_owner_is_told_once(monkeypatch: pytest.MonkeyPatch) -> None:
    known, anna = waiting(), seller()
    give_right_without_owner(monkeypatch, anna)

    for minutes in (55, 60, 90, 120):
        remind_due(clock_says(minutes=minutes))
    deliver_twice(clock=clock_says(minutes=120).clock)

    told = Notification.objects.filter(recipient=anna).values_list("text", flat=True)
    assert [*told] == [
        f"Szef nie zdążył. Ofertę {known.number} możesz wysłać bez niego. Klient czeka do 11:00."
    ]


def test_offer_asked_about_after_its_deadline_may_go_out_at_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    known, anna = offer(), seller()
    give_right_without_owner(monkeypatch, anna)
    write(boss(), known, saying(typed()))
    late = replace(as_(boss()), clock=clock_says(minutes=61).clock)
    ask_approval(late, offer_id=known.pk, version=2)

    remind_due(clock_says(minutes=95))
    deliver_twice(clock=clock_says(minutes=95).clock)

    assert Notification.objects.filter(recipient=anna).count() == 1


def test_deadline_on_another_day_comes_with_its_date() -> None:
    known = of_anna(anna := seller(), offer())
    write(anna, known, saying(typed()))
    tomorrow = datetime.fromisoformat("2027-01-15T10:30:00+01:00")
    Offer.objects.filter(pk=known.pk).update(answer_due_at=tomorrow)
    ask_approval(as_(anna), offer_id=known.pk, version=2)

    deliver_twice()

    ((_who, text),) = heard("tell_about_decision")
    assert text.endswith("Klient czeka do 15.01.2027, 10:30.")


def _approve(known: Offer) -> None:
    approve_offer(as_(boss()), offer_id=known.pk, version=3)


def _return(known: Offer) -> None:
    return_offer(as_(boss()), offer_id=known.pk, version=3, note="Pan Jan chce taniej")


def _send(known: Offer) -> None:
    approve_and_send(as_(boss()), offer_id=known.pk, version=3)


@pytest.mark.parametrize(
    ("decide", "source", "text"),
    [
        (_approve, "tell_decision", "Oferta {} jest zatwierdzona. Wyślij ją do klienta."),
        (_return, "tell_decision", "Oferta {} wróciła do poprawy. Uwaga jest przy ofercie."),
        (_send, "tell_sent", "Oferta {} jest zatwierdzona i wysłana: {owner}."),
    ],
)
def test_lead_learns_the_decision(decide: Callable[[Offer], None], source: str, text: str) -> None:
    known = of_anna(seller(), waiting())

    decide(known)
    deliver_twice()

    said = text.format(known.number, owner=boss().full_name)
    assert heard(source) == {(ANNA, said)}


@pytest.mark.parametrize(
    ("send", "text"),
    [
        (
            lambda pk: mark_sent(as_(boss()), offer_id=pk, version=2),
            "Oferta {} jest wysłana do klienta: {owner}.",
        ),
        (
            lambda pk: _without_a_decision(as_(boss()), pk),
            "Oferta {} wyszła do klienta bez decyzji szefa: {owner}.",
        ),
    ],
    ids=["by the owner", "without the owner"],
)
def test_lead_learns_that_somebody_else_has_sent_the_offer(
    send: Callable[[UUID], None], text: str
) -> None:
    known = of_anna(seller(), offer())
    write(boss(), known, saying(typed()))

    send(known.pk)
    deliver_twice()

    assert heard("tell_sent") == {(ANNA, text.format(known.number, owner=boss().full_name))}


def _without_a_decision(ctx: Context, pk: UUID) -> None:
    ask_approval(ctx, offer_id=pk, version=2)
    send_unapproved(ctx, offer_id=pk, version=3, reason=WithoutReason.NO_ANSWER)


def test_lead_learns_that_a_colleague_has_sent_an_offer_already_approved() -> None:
    known, colleague = of_anna(seller(), approved()), staff("piotr@example.test", role=Role.OWNER)

    mark_sent(as_(colleague), offer_id=known.pk, version=known.version)
    deliver_twice()

    said = f"Oferta {known.number} jest wysłana do klienta: {colleague.full_name}."
    assert heard("tell_sent") == {(ANNA, said)}


def test_owner_who_leads_reads_once_about_an_offer_sent_without_them() -> None:
    owner, other = boss(), staff("drugi-szef@example.test", role=Role.OWNER)
    known = waiting()
    assert card(owner, known).row.lead_id == owner.pk

    send_unapproved(
        as_(other), offer_id=known.pk, version=known.version, reason=WithoutReason.NO_ANSWER
    )
    deliver_twice()

    assert Notification.objects.filter(recipient=owner, source__contains="tell_sent").count() == 1


def test_person_who_asked_hears_when_nobody_leads() -> None:
    anna, known = seller(), free_offer()
    write(anna, known, saying(typed()))
    ask_approval(as_(anna), offer_id=known.pk, version=2)

    approve_offer(as_(boss()), offer_id=known.pk, version=3)
    deliver_twice()

    assert {who for who, _text in heard("tell_decision")} == {ANNA}


def test_owner_learns_who_took_an_offer_and_the_new_lead_that_it_is_theirs() -> None:
    anna, piotr, known = seller(), seller(email="piotr@example.test"), free_offer()

    take_offer(as_(anna), offer_id=known.pk)
    deliver_twice()
    assert heard("tell_lead") == {(OWNER, f"{anna.full_name} zajmuje się ofertą {known.number}.")}
    Notification.objects.all().delete()
    hand_over(as_(anna), offer_id=known.pk, person_id=piotr.pk)
    deliver_twice()

    told = (piotr.email, f"{anna.full_name} oddaje Ci prowadzenie oferty {known.number}.")
    assert told in heard("tell_lead")
    assert len(heard("tell_lead") - {told}) <= 1


def test_each_new_lead_reads_who_gave_it_to_them_also_when_the_message_comes_late() -> None:
    anna, piotr = seller(), seller(email="piotr@example.test")
    known = of_anna(anna, offer())
    hand_over(as_(anna), offer_id=known.pk, person_id=piotr.pk)

    # Only now, when Anna leads it no more.
    deliver_twice()

    said = "{} oddaje Ci prowadzenie oferty " + f"{known.number}."
    assert heard("tell_lead") == {
        (ANNA, said.format(boss().full_name)),
        (piotr.email, said.format(anna.full_name)),
    }


def test_undone_approval_is_told_to_the_lead_and_to_whoever_approved() -> None:
    anna, piotr = seller(), seller(email="piotr@example.test")
    known = of_anna(anna, approved())

    write(piotr, known, saying(typed(price="90.00")))
    deliver_twice()

    who = piotr.full_name
    assert heard("tell_undone") == {
        (
            ANNA,
            f"{who} zmienia zatwierdzoną ofertę {known.number}, więc potrzebna jest nowa decyzja.",
        ),
        (
            OWNER,
            f"{who} zmienia ofertę {known.number} po Twoim zatwierdzeniu. "
            "Zatwierdzenie przestaje obowiązywać.",
        ),
    }


def test_deputy_learns_that_their_approval_is_undone() -> None:
    anna, piotr = seller(), seller(email="piotr@example.test")
    known = of_anna(anna, waiting())
    set_deputy(as_(boss()), person_id=piotr.pk, last_day=TODAY)
    approve_offer(as_(piotr), offer_id=known.pk, version=3)

    write(anna, known, saying(typed(price="90.00")))
    deliver_twice()

    # The lead changed it, so only the deputy has something to learn.
    assert {who for who, _text in heard("tell_undone")} == {piotr.email}


def test_change_of_a_draft_or_of_a_note_is_told_to_nobody() -> None:
    known = of_anna(seller(), offer())
    write(boss(), known, saying(typed()))

    deliver_twice()

    assert heard("tell_undone") == set()


def test_nobody_hears_about_what_they_did_themselves() -> None:
    send_unapproved(
        as_(boss()), offer_id=waiting().pk, version=3, reason=WithoutReason.CUSTOMER_WAITS
    )

    deliver_twice()

    assert not Notification.objects.filter(source__startswith="offers.").exists()


def test_approved_offer_that_nobody_sends_is_remembered_after_an_hour_of_work() -> None:
    known = of_anna(seller(), approved())
    remind_due(clock_says(minutes=59))
    assert not Event.objects.filter(type="offer.sending.due").exists()

    for minutes in (60, 61, 600):
        remind_due(clock_says(minutes=minutes))
    deliver_twice(clock=clock_says(minutes=600).clock)

    assert heard("tell_unsent") == {
        (ANNA, f"Zatwierdzona oferta {known.number} czeka na wysłanie."),
        (OWNER, f"Oferta {known.number} jest zatwierdzona i jeszcze niewysłana."),
    }


def test_approved_offer_of_a_closed_case_needs_no_reminder() -> None:
    known = approved()
    Offer.objects.filter(pk=known.pk).update(case_id=closed(boss()).pk)

    with capture_logs() as logged:
        remind_due(clock_says(hours=2))

    assert logged == []
    assert not Event.objects.filter(type="offer.sending.due").exists()


def test_offers_already_told_about_leave_room_for_the_others(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(schedule, "_MOST_AT_ONCE", 1)
    first, second = approved(), approved()

    for _ in range(3):
        remind_due(clock_says(hours=2))

    told = Event.objects.filter(type="offer.sending.due").values_list("subject_id", flat=True)
    assert len(told) == 2
    assert {*told} == {first.pk, second.pk}


def test_sent_offer_reminds_about_no_sending() -> None:
    known = approved()
    mark_sent(as_(boss()), offer_id=known.pk, version=4)

    remind_due(clock_says(days=1))

    assert not Event.objects.filter(type="offer.sending.due").exists()


def test_ending_offer_is_told_about_once_for_each_version() -> None:
    known = ending()

    for hours in (0, 1, 24):
        watch_validity(clock_says(hours=hours))

    event = Event.objects.get(type="offer.ending")
    assert event.payload["data"] == {"version": 1, "valid_until": "2027-01-17"}
    start_version(as_(boss()), offer_id=known.pk, version=3)
    write(boss(), known, saying(typed(), valid_until=TODAY + timedelta(days=10)))
    known.refresh_from_db()
    mark_sent(as_(boss()), offer_id=known.pk, version=known.version)
    watch_validity(clock_says(days=7))
    assert Event.objects.filter(type="offer.ending").count() == 2


def test_offer_is_not_ending_too_early_nor_when_given_for_a_moment() -> None:
    sent_days_ago(7, TODAY + timedelta(days=4))
    sent_days_ago(0, TODAY + timedelta(days=3))

    watch_validity(clock_says())

    assert not Event.objects.filter(type="offer.ending").exists()


def test_offer_of_a_closed_case_needs_no_reminder() -> None:
    known = ending()
    Offer.objects.filter(pk=known.pk).update(case_id=closed(boss()).pk)

    watch_validity(clock_says())

    assert not Event.objects.filter(type="offer.ending").exists()
    with pytest.raises(errors.OfferCaseClosedError):
        remind_ending(as_(boss()), offer_id=known.pk)


def test_clock_expires_only_what_is_over_and_sends_nothing() -> None:
    """KA 4 of step 1.15 and S107."""
    over, still, waits = outdated(), sent(), waiting()
    before = Event.objects.filter(type="offer.version.sent").count()

    for _ in range(2):
        watch_validity(clock_says())
        remind_due(clock_says(days=30))

    states = []
    for known in (over, still, waits):
        known.refresh_from_db()
        states.append(known.state)
    assert states == [OfferState.EXPIRED, OfferState.SENT, OfferState.WAITING]
    assert Event.objects.filter(type="offer.expired").count() == 1
    assert Event.objects.filter(type="offer.version.sent").count() == before


def test_messages_carry_no_price_and_no_word_of_the_customer() -> None:
    known = of_anna(seller(), waiting(None, typed(price="7654.32"), intro="Pan Jan"))
    _return(known)
    remind_due(clock_says(hours=1))
    deliver_twice(clock=clock_says(hours=1).clock)

    texts = " ".join(Notification.objects.values_list("text", flat=True))
    assert known.number in texts
    assert "7654" not in texts
    assert "Jan" not in texts


def test_person_from_the_shop_hears_nothing() -> None:
    staff("lada@example.test", role=Role.SHOP)
    _approve(waiting())

    deliver_twice()

    assert not Notification.objects.filter(recipient__email="lada@example.test").exists()
