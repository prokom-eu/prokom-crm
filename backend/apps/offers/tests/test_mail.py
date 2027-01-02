"""The mail that carries an offer to the customer (docs/07 §5). Every address is made up."""

from collections.abc import Callable
from dataclasses import asdict, replace
from datetime import datetime, time, timedelta
from typing import Any
from uuid import UUID

import pytest
import time_machine

from apps.offers.application import errors
from apps.offers.application.commands import (
    approve_and_send,
    mark_sent,
    reject_offer,
    send_mail,
    send_unapproved,
    start_version,
)
from apps.offers.application.links import address_of
from apps.offers.application.mailing import MailDraft, mail_draft
from apps.offers.application.rules import COMPANY_EMAIL, MAIL_TEXTS
from apps.offers.domain.approval import WithoutReason
from apps.offers.domain.content import Block
from apps.offers.domain.mailing import WhyNotMailed
from apps.offers.domain.states import OfferState
from apps.offers.models import Offer, OfferMail, OfferPdf
from apps.offers.tests.api import Panel
from apps.offers.tests.builders import (
    approved,
    letter,
    offer_in,
    outdated,
    saying,
    sent,
    typed,
    waiting,
    write,
    written,
)
from core.actions.application.context import Context
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW
from core.calendar.business_calendar import COMPANY_ZONE
from core.calendar.clock import FixedClock
from core.domain.lines import BusinessLine
from core.events.application.deliveries import deliver_due
from core.events.models import Event, EventDelivery
from core.modules.tests.builders import turn
from core.notifications.models import Notification
from core.settings.application.commands import change_setting
from core.settings.registry import InvalidSettingError
from tests.company import ANNA, as_, boss, customer, seller
from tests.events import deliver_twice
from tests.fakes import FakePdf, InMemoryMailer
from tests.work import give_customer, led_by

pytestmark = pytest.mark.django_db
SHORTLY = FixedClock(NOW + timedelta(minutes=1))


@pytest.fixture(autouse=True)
def mailbox(monkeypatch: pytest.MonkeyPatch) -> type[InMemoryMailer]:
    monkeypatch.setattr(InMemoryMailer, "sent", [])
    return InMemoryMailer


def mailed(known: Offer, number: int = 1, **fields: str) -> UUID:
    return send_mail(as_(boss()), offer_id=known.pk, number=number, mail=letter(**fields))


def offer_of_anna() -> Offer:
    """The customer has one person, and the person has an address."""
    case = led_by(boss(), BusinessLine.BUSINESS)
    give_customer(case.pk, customer("Karczma Ćwiczebna", person=ANNA).pk)
    known = offer_in(case.pk)
    write(boss(), known, saying(typed(), blocks=frozenset(Block)))
    known.refresh_from_db()
    return known


def boss_at(moment: datetime) -> Context:
    return replace(as_(boss()), clock=FixedClock(moment))


def failed_because() -> str:
    known = OfferMail.objects.get()
    assert known.failed_at
    return known.failed_because


def draft(known: Offer) -> MailDraft:
    return mail_draft(boss(), known.pk, 1)


def test_mail_carries_the_words_of_the_person_the_link_and_the_kept_file(
    mailbox: type[InMemoryMailer],
) -> None:
    known = sent()
    mailed(known, subject="Oferta  na\nkamery")

    deliver_twice(clock=SHORTLY)

    (mail,) = mailbox.sent
    assert (mail.to, mail.subject) == ("klient@example.test", "Oferta na kamery")
    assert mail.text.startswith("Dzień dobry, przesyłamy ofertę.")
    assert mail.text.endswith(address_of(known.versions.get()))
    assert mail.reply_to == known.versions.get().issuer.email
    assert mail.file_name == f"Oferta {known.number.replace('/', '-')}.pdf"
    assert len(mail.pdf) == OfferPdf.objects.get().size
    assert OfferMail.objects.get().went_out_at == SHORTLY.now()


def test_log_says_that_a_mail_went_out_and_not_to_whom() -> None:
    mail_id = mailed(sent())
    deliver_twice(clock=SHORTLY)

    asked, gone = (Event.objects.get(type=f"offer.mail.{one}") for one in ("asked", "sent"))

    assert asked.payload == gone.payload == {"data": {"version": 1, "mail_id": str(mail_id)}}
    assert (asked.actor_id, gone.automation) == (boss().pk, "offers.send_mail")


def test_approve_and_send_sends_the_mail_too(mailbox: type[InMemoryMailer]) -> None:
    known = waiting()
    body = {"version": 3, "mail": asdict(letter())}

    with time_machine.travel(NOW, tick=False):
        answer = Panel(boss()).ask("post", f"/{known.pk}/approval/send", body, key="k1")
    deliver_due(SHORTLY)

    assert answer.status_code == 200
    known.refresh_from_db()
    assert known.state == OfferState.SENT
    assert [one.to for one in mailbox.sent] == ["klient@example.test"]


def test_offer_sent_without_the_owner_goes_by_mail_too(mailbox: type[InMemoryMailer]) -> None:
    known = waiting()
    reason = WithoutReason.NO_ANSWER

    send_unapproved(as_(boss()), offer_id=known.pk, version=3, reason=reason, mail=letter())
    deliver_due(SHORTLY)

    assert len(mailbox.sent) == 1


def test_sending_without_a_mail_mails_nobody(mailbox: type[InMemoryMailer]) -> None:
    approve_and_send(as_(boss()), offer_id=waiting().pk, version=3)
    deliver_due(SHORTLY)

    assert mailbox.sent == []


def test_mail_waits_for_its_file(
    mailbox: type[InMemoryMailer], monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(_self: FakePdf, _html: str) -> bytes:
        raise OSError

    mailed(sent())
    with monkeypatch.context() as paper:
        paper.setattr(FakePdf, "render", broken)
        deliver_due(SHORTLY)
    assert mailbox.sent == []

    deliver_due(FixedClock(NOW + timedelta(minutes=10)))
    deliver_due(FixedClock(NOW + timedelta(minutes=20)))

    assert len(mailbox.sent) == 1


def test_mailbox_that_does_not_answer_is_tried_again_and_then_the_person_hears(
    mailbox: type[InMemoryMailer], monkeypatch: pytest.MonkeyPatch
) -> None:
    anna = seller()
    known = sent(anna)
    send_mail(as_(anna), offer_id=known.pk, number=1, mail=letter())
    monkeypatch.setattr(mailbox, "fails_with", errors.MailUnavailableError())

    deliver_due(SHORTLY)
    assert EventDelivery.objects.filter(subscriber="offers.send_mail").exists()
    assert not Notification.objects.filter(text__contains="nie doszedł").exists()
    monkeypatch.setattr(mailbox, "fails_with", None)
    # Also when nobody has tried for hours: the customer may have got the offer another way.
    deliver_twice(clock=FixedClock(NOW + timedelta(hours=2)))

    told = Notification.objects.get(text__contains="nie doszedł")
    assert told.recipient == anna
    assert told.text.startswith(f"Mail z ofertą {known.number} nie doszedł: poczta nie działa")
    assert failed_because() == WhyNotMailed.LATE
    assert mailbox.sent == []


def test_wrong_address_is_told_at_once(
    mailbox: type[InMemoryMailer], monkeypatch: pytest.MonkeyPatch
) -> None:
    mailed(sent())
    monkeypatch.setattr(mailbox, "fails_with", errors.MailLostError(WhyNotMailed.ADDRESS))

    deliver_twice(clock=SHORTLY)

    told = Notification.objects.get(text__contains="nie ma takiego adresu")
    assert told.recipient == boss()
    assert "klient@example.test" not in told.text
    assert not EventDelivery.objects.filter(subscriber="offers.send_mail").exists()


def refuse(known: Offer) -> None:
    reject_offer(as_(boss()), offer_id=known.pk, version=3)


def send_next_version(known: Offer) -> None:
    later = boss_at(SHORTLY.now())
    start_version(later, offer_id=known.pk, version=3)
    mark_sent(later, offer_id=known.pk, version=4)


def turn_off(_known: Offer) -> None:
    turn("offers", on=False)


def close_account(_known: Offer) -> None:
    StaffUser.objects.update(is_active=False)


@pytest.mark.parametrize(
    ("change", "why"),
    [
        (refuse, WhyNotMailed.CHANGED),
        (send_next_version, WhyNotMailed.CHANGED),
        (turn_off, WhyNotMailed.STOPPED),
        (close_account, WhyNotMailed.STOPPED),
    ],
)
def test_offer_that_has_changed_since_the_click_does_not_go_out(
    mailbox: type[InMemoryMailer], change: Callable[[Offer], None], why: WhyNotMailed
) -> None:
    known = sent()
    mailed(known)
    change(known)

    deliver_due(FixedClock(NOW + timedelta(minutes=2)))

    assert mailbox.sent == []
    assert failed_because() == why
    deliver_due(FixedClock(NOW + timedelta(minutes=3)))
    assert not Notification.objects.filter(text__contains="poczta").exists()


def test_mail_asked_for_on_the_last_day_does_not_go_out_on_the_next(
    mailbox: type[InMemoryMailer],
) -> None:
    known = sent()
    last = datetime.combine(known.versions.get().valid_until, time(23, 30), COMPANY_ZONE)
    late = boss_at(last)
    send_mail(late, offer_id=known.pk, number=1, mail=letter())

    deliver_twice(clock=FixedClock(last + timedelta(hours=1)))

    assert mailbox.sent == []
    assert failed_because() == WhyNotMailed.CHANGED


def test_older_price_does_not_follow_a_newer_one() -> None:
    known = sent()
    send_next_version(known)

    with pytest.raises(errors.OfferReplacedError):
        mailed(known, number=1)


def test_mail_that_may_have_arrived_is_not_sent_again(
    mailbox: type[InMemoryMailer], monkeypatch: pytest.MonkeyPatch
) -> None:
    mailed(sent())
    monkeypatch.setattr(mailbox, "fails_with", errors.MailLostError(WhyNotMailed.UNKNOWN))
    deliver_twice(clock=SHORTLY)
    monkeypatch.setattr(mailbox, "fails_with", None)
    deliver_twice(clock=FixedClock(NOW + timedelta(minutes=30)))

    assert mailbox.sent == []
    assert Notification.objects.filter(text__startswith="Nie wiemy, czy mail").exists()


def test_answer_goes_to_the_company_when_the_offer_does_not_name_its_author(
    mailbox: type[InMemoryMailer],
) -> None:
    known = offer_of_anna()
    write(boss(), known, saying(typed(), blocks=frozenset(Block) - {Block.CONTACT}))
    known.refresh_from_db()
    change_setting(as_(boss()), key=COMPANY_EMAIL.key, value="biuro@example.test")
    mark_sent(as_(boss()), offer_id=known.pk, version=known.version, mail=letter())

    deliver_twice(clock=SHORTLY)

    assert [one.reply_to for one in mailbox.sent] == ["biuro@example.test"]


@pytest.mark.parametrize("written", [str, str.upper, lambda one: one.partition("://")[2]])
def test_link_pasted_by_the_person_does_not_stay_in_the_database(
    written: Callable[[str], str],
) -> None:
    known = sent()
    address = written(address_of(known.versions.get()))

    mailed(known, subject=f"Oferta {address}", text=f"Oferta: {address}\nPozdrawiam")

    kept = OfferMail.objects.get()
    assert (kept.subject, kept.text) == ("Oferta", "Oferta: \nPozdrawiam")


def test_nobody_writes_to_the_whole_world_from_the_mailbox_of_the_company() -> None:
    known = sent()
    for _ in range(20):
        mailed(known)

    with time_machine.travel(NOW, tick=False):
        answer = Panel(boss()).ask(
            "post", f"/{known.pk}/versions/1/mail", asdict(letter()), key="k1"
        )

    assert (answer.status_code, answer.json()["code"]) == (429, "too_many_mails")
    assert answer["Retry-After"] == "3600"
    other = waiting()
    with pytest.raises(errors.TooManyMailsError):
        approve_and_send(as_(boss()), offer_id=other.pk, version=3, mail=letter())
    later = boss_at(NOW + timedelta(hours=1))
    send_mail(later, offer_id=known.pk, number=1, mail=letter())


def test_offer_without_a_customer_shows_everybody_only_their_own_mails() -> None:
    known = sent()
    mailed(known)

    assert len(draft(known).earlier) == 1
    assert mail_draft(seller(), known.pk, 1).earlier == []


def test_offer_that_cannot_be_printed_does_not_blame_the_mailbox(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def broken(_self: FakePdf, _html: str) -> bytes:
        raise OSError

    monkeypatch.setattr(FakePdf, "render", broken)
    mailed(sent())
    deliver_due(FixedClock(NOW + timedelta(hours=2)))
    deliver_due(FixedClock(NOW + timedelta(hours=2, minutes=1)))

    assert Notification.objects.filter(text__contains="nie udało się przygotować pliku").exists()


def test_without_a_mailbox_the_person_copies_the_text(settings: Any) -> None:
    settings.MAILER_ADAPTER = ""
    known = approved()

    shown = Panel(boss()).ask("get", f"/{known.pk}/versions/1/mail").json()
    body = {"version": known.version, "mail": asdict(letter())}
    with time_machine.travel(NOW, tick=False):
        refusal = Panel(seller()).ask("post", f"/{known.pk}/sent", body, key="k1")

    assert (shown["may_send"], known.number in shown["text"]) == (False, True)
    assert (refusal.status_code, refusal.json()["code"]) == (409, "mail_off")
    known.refresh_from_db()
    assert known.state == OfferState.APPROVED


def test_draft_names_the_main_person_and_what_the_offer_shows() -> None:
    known = offer_of_anna()

    shown = draft(known)

    assert (shown.to, shown.subject) == (ANNA.email, f"Oferta {known.number}")
    assert f"ofertę {known.number}. Jest ważna do " in shown.text
    assert shown.text.endswith(f"Pozdrawiamy\n{boss().full_name}\nPRO-KOM")
    assert "{" not in shown.text


def test_offer_that_does_not_show_who_made_it_does_not_say_it_in_the_mail() -> None:
    known = offer_of_anna()
    write(boss(), known, saying(typed(), blocks=frozenset(Block) - {Block.CONTACT}))

    assert draft(known).text.endswith("Pozdrawiamy\nPRO-KOM")


def test_screen_shows_earlier_mails_of_the_version() -> None:
    known = sent()
    mailed(known)
    deliver_due(SHORTLY)
    mailed(known, to="drugi@example.test")

    earlier = Panel(boss()).ask("get", f"/{known.pk}/versions/1/mail").json()["earlier"]

    assert [(one["to"], one["went_out_at"] is None) for one in earlier] == [
        ("klient@example.test", False),
        ("drugi@example.test", True),
    ]


def test_person_who_does_not_see_the_customer_sees_and_sends_nothing() -> None:
    known = offer_of_anna()
    mark_sent(as_(boss()), offer_id=known.pk, version=known.version, mail=letter())
    turn("customers", on=False)

    shown = draft(known)

    assert (shown.to, shown.earlier) == ("", [])
    assert "Karczma" not in shown.text
    with pytest.raises(errors.OfferLinkHiddenError):
        mailed(known)


def test_refused_version_is_not_sent_again_and_the_next_one_is() -> None:
    known = sent()
    reject_offer(as_(boss()), offer_id=known.pk, version=3)
    with pytest.raises(errors.OfferRefusedError):
        mailed(known)

    start_version(as_(boss()), offer_id=known.pk, version=4)
    with pytest.raises(errors.OfferRefusedError):
        mailed(known)
    mark_sent(as_(boss()), offer_id=known.pk, version=5, mail=letter())

    assert OfferMail.objects.get().version.number == 2


def test_outdated_offer_is_not_mailed() -> None:
    with pytest.raises(errors.OfferOutdatedError):
        mailed(outdated())


@pytest.mark.parametrize("to", ["", "klient", "a@example.test, b@example.test", "a@b.test\nBcc: c"])
def test_mail_goes_to_exactly_one_address(to: str) -> None:
    with pytest.raises(errors.MailAddressError):
        mailed(sent(), to=to)


def test_empty_mail_is_refused() -> None:
    known = sent()
    with pytest.raises(errors.MailEmptyError):
        mailed(known, subject=" \n")
    with pytest.raises(errors.MailEmptyError):
        mailed(known, text=" \n")


def test_the_same_click_twice_is_one_mail() -> None:
    known = sent()

    with time_machine.travel(NOW, tick=False):
        panel = Panel(boss())
        first, second = (
            panel.ask("post", f"/{known.pk}/versions/1/mail", asdict(letter()), key="k1")
            for _ in range(2)
        )

    assert (first.status_code, first.json()) == (201, second.json())
    assert OfferMail.objects.count() == 1


@pytest.mark.parametrize("text", ["", "Oferta {numer}", 7])
def test_wrong_text_of_a_line_is_refused(text: object) -> None:
    with pytest.raises(InvalidSettingError):
        MAIL_TEXTS[BusinessLine.BUSINESS].read(text)


def test_mail_that_nobody_may_send_leaves_the_offer_where_it_was() -> None:
    known = written()
    wrong = replace(letter(), to="klient")

    with pytest.raises(errors.OfferNotApprovedError):
        mark_sent(as_(seller()), offer_id=known.pk, version=known.version, mail=wrong)
    with pytest.raises(errors.MailAddressError):
        mark_sent(as_(boss()), offer_id=known.pk, version=known.version, mail=wrong)

    known.refresh_from_db()
    assert known.state == OfferState.DRAFT
