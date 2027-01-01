"""What happens to an offer after it is written: KA 1 and 6 of step 1.14."""

from collections.abc import Callable
from dataclasses import replace
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest

from apps.cases.application.errors import CaseNotTakenError, InvalidOutcomeReasonError
from apps.cases.application.queries import case_card
from apps.offers.application import errors
from apps.offers.application.commands import (
    accept_offer,
    add_comment,
    add_line,
    approve_and_send,
    approve_offer,
    ask_approval,
    copy_offer,
    deliver_mail,
    edit_offer,
    expire_offer,
    give_up_mail,
    hand_over,
    join_offer,
    keep_pdf,
    make_link,
    mark_sent,
    note_opening,
    note_unapproved_seen,
    reject_offer,
    remind_decision,
    remind_ending,
    remind_sending,
    remove_line,
    return_offer,
    save_line,
    send_mail,
    send_unapproved,
    set_answer_due,
    start_version,
    take_offer,
    withdraw_approval,
)
from apps.offers.application.dto import CostsData, VariantData
from apps.offers.application.expiring import outdated_offers
from apps.offers.application.queries import offer_card, preview, version_card
from apps.offers.domain.approval import WithoutReason
from apps.offers.domain.content import Layout, LineKind
from apps.offers.domain.pricing import Basis
from apps.offers.domain.states import OfferKind, OfferState, OfferStateError
from apps.offers.models import Offer, OfferVariant, OfferVersion
from apps.offers.tests.builders import (
    again,
    card,
    copied,
    letter,
    line_seen,
    lines_of,
    offer,
    offer_in,
    saying,
    sent,
    typed,
    write,
    written,
)
from core.actions.application.context import Context
from core.actions.registry import registry
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW
from core.calendar.clock import FixedClock
from core.domain.ids import new_id
from core.events.domain.actor import Actor
from core.events.models import Event
from core.permissions.roles import Role
from tests.company import as_, boss, customer, seller
from tests.goods import TODAY, change, new_price, pln, priced
from tests.work import closed, give_customer, led_by, new_case, why_lost, why_won

pytestmark = pytest.mark.django_db
TWO = Layout.COMPARISON
LATER = "2027-02-20T09:00:00+01:00"


def not_on_the_list(one: Offer) -> None:
    with pytest.raises(errors.UnapprovedSeenError):
        note_unapproved_seen(as_(boss()), offer_id=one.pk, number=1)


def near_the_end(one: Offer) -> None:
    """Sent today for a week, so four days from now three of them are left."""
    later = replace(as_(boss()), clock=FixedClock(NOW + timedelta(days=4)))
    remind_ending(later, offer_id=one.pk)


def already_led(one: Offer) -> None:
    with pytest.raises(errors.OfferTakenError):
        take_offer(as_(seller()), offer_id=one.pk)


def night(moment: str = LATER) -> Context:
    """An automation that runs at night."""
    return Context(
        actor=Actor.automated("offers.nightly"),
        granted={"offers.edit"},
        clock=FixedClock(datetime.fromisoformat(moment)),
    )


def state_of(known: Offer) -> OfferState:
    known.refresh_from_db()
    return OfferState(known.state)


def compared() -> Offer:
    known = offer()
    variants = tuple(
        VariantData(name=name, lines=(typed(price=price),))
        for name, price in (("Oszczędny", "100.00"), ("Wygodny", "200.00"))
    )
    write(boss(), known, saying(layout=TWO, variants=variants))
    mark_sent(as_(boss()), offer_id=known.pk, version=2)
    return known


def test_sent_offer_says_when_and_leaves_one_event() -> None:
    known = offer()
    write(boss(), known, saying(typed()))

    mark_sent(as_(boss()), offer_id=known.pk, version=2)

    shown = card(boss(), known)
    assert (shown.row.state, shown.row.version) == (OfferState.SENT, 3)
    assert shown.content.sent_at == as_(boss()).clock.now()
    event = Event.objects.get(type="offer.version.sent")
    assert (event.case_id, event.payload) == (
        known.case_id,
        {"data": {"version": 1, "kind": "FULL", "approval": "BY_SENDER"}},
    )
    name = boss().full_name
    assert (shown.content.sent_by_name, shown.row.sent_by_name) == (name, name)


def test_full_offer_waits_for_the_owner_of_the_company_and_a_quick_one_does_not() -> None:
    anna = seller()
    full, quick = offer(anna), offer(anna, kind=OfferKind.QUICK)
    for known in (full, quick):
        write(anna, known, saying(typed()))

    with pytest.raises(errors.OfferNotApprovedError):
        mark_sent(as_(anna), offer_id=full.pk, version=2)
    mark_sent(as_(anna), offer_id=quick.pk, version=2)

    assert (state_of(full), state_of(quick)) == (OfferState.DRAFT, OfferState.SENT)


@pytest.mark.parametrize(
    "content",
    [
        saying,
        lambda: saying(typed(kind=LineKind.TEXT)),
        lambda: saying(layout=TWO, variants=(VariantData(lines=(typed(),)), VariantData())),
    ],
)
def test_offer_with_nothing_to_pay_for_is_not_sent(content: Callable[[], Any]) -> None:
    known = offer()
    write(boss(), known, content())

    with pytest.raises(errors.OfferEmptyError):
        mark_sent(as_(boss()), offer_id=known.pk, version=2)


def test_offer_whose_day_has_passed_is_not_sent() -> None:
    known = offer()
    write(boss(), known, saying(typed(), valid_until=TODAY - timedelta(days=1)))

    with pytest.raises(errors.OfferOutdatedError):
        mark_sent(as_(boss()), offer_id=known.pk, version=2)


# Everything that can be done to an offer; a new action has to be added here.
def no_such_mail(known: Offer, attempt: Callable[..., None], **more: object) -> None:
    with pytest.raises(errors.MailNotWaitingError):
        attempt(night(), offer_id=known.pk, mail_id=new_id(), **more)


ATTEMPTS: dict[str, Callable[[Offer, int], object]] = {
    "offers.edit_version": lambda one, seen: edit_offer(
        as_(boss()), offer_id=one.pk, version=seen, content=saying(typed(price="1.00"))
    ),
    "offers.mark_sent": lambda one, seen: mark_sent(as_(boss()), offer_id=one.pk, version=seen),
    "offers.copy": lambda one, _seen: copy_offer(
        as_(boss()), offer_id=one.pk, case_id=led_by(boss()).pk
    ),
    "offers.ask_approval": lambda one, seen: ask_approval(
        as_(boss()), offer_id=one.pk, version=seen
    ),
    "offers.withdraw_approval": lambda one, seen: withdraw_approval(
        as_(boss()), offer_id=one.pk, version=seen
    ),
    "offers.approve": lambda one, seen: approve_offer(as_(boss()), offer_id=one.pk, version=seen),
    "offers.approve_and_send": lambda one, seen: approve_and_send(
        as_(boss()), offer_id=one.pk, version=seen
    ),
    "offers.return": lambda one, seen: return_offer(
        as_(boss()), offer_id=one.pk, version=seen, note="Popraw cenę"
    ),
    "offers.send_unapproved": lambda one, seen: send_unapproved(
        as_(boss()), offer_id=one.pk, version=seen, reason=WithoutReason.NO_ANSWER
    ),
    "offers.note_opening": lambda one, _seen: note_opening(as_(boss()), offer_id=one.pk),
    "offers.set_answer_due": lambda one, _seen: set_answer_due(
        as_(boss()), offer_id=one.pk, answer_due_at=NOW + timedelta(hours=1)
    ),
    "offers.remind_decision": lambda one, _seen: remind_decision(as_(boss()), offer_id=one.pk),
    "offers.note_unapproved_seen": lambda one, _seen: not_on_the_list(one),
    "offers.remind_sending": lambda one, _seen: remind_sending(as_(boss()), offer_id=one.pk),
    "offers.remind_ending": lambda one, _seen: near_the_end(one),
    "offers.save_line": lambda one, _seen: save_line(
        as_(boss()),
        offer_id=one.pk,
        line_version=line_seen(one)[1],
        line=typed(price="1.00", id=line_seen(one)[0]),
    ),
    "offers.add_line": lambda one, _seen: add_line(
        as_(boss()),
        offer_id=one.pk,
        variant_id=OfferVariant.objects.get(version__offer=one).pk,
        line=typed(),
    ),
    "offers.remove_line": lambda one, _seen: remove_line(
        as_(boss()), offer_id=one.pk, line_id=line_seen(one)[0], line_version=line_seen(one)[1]
    ),
    "offers.take": lambda one, _seen: already_led(one),
    "offers.join": lambda one, _seen: join_offer(as_(seller()), offer_id=one.pk),
    "offers.hand_over": lambda one, _seen: hand_over(
        as_(boss()), offer_id=one.pk, person_id=seller().pk
    ),
    "offers.comment": lambda one, _seen: add_comment(as_(boss()), offer_id=one.pk, text="Pilne"),
    "offers.accept": lambda one, seen: accept_offer(
        as_(boss()), offer_id=one.pk, version=seen, reason_id=why_won()
    ),
    "offers.reject": lambda one, seen: reject_offer(as_(boss()), offer_id=one.pk, version=seen),
    "offers.expire": lambda one, _seen: expire_offer(night(), offer_id=one.pk),
    "offers.make_link": lambda one, _seen: make_link(as_(boss()), offer_id=one.pk, number=1),
    "offers.send_mail": lambda one, _seen: send_mail(
        as_(boss()), offer_id=one.pk, number=1, mail=letter()
    ),
    "offers.deliver_mail": lambda one, _seen: no_such_mail(one, deliver_mail),
    "offers.give_up_mail": lambda one, _seen: no_such_mail(one, give_up_mail, refused=True),
    "offers.keep_pdf": lambda one, _seen: keep_pdf(night(), offer_id=one.pk, number=1),
    "offers.start_version": lambda one, seen: start_version(
        as_(boss()), offer_id=one.pk, version=seen
    ),
}


ONLY_BEFORE_SENDING = {
    "offers.remind_sending",
    "offers.edit_version",
    "offers.mark_sent",
    "offers.ask_approval",
    "offers.withdraw_approval",
    "offers.approve",
    "offers.approve_and_send",
    "offers.return",
    "offers.send_unapproved",
    "offers.note_opening",
    "offers.set_answer_due",
    "offers.remind_decision",
    "offers.save_line",
    "offers.add_line",
    "offers.remove_line",
}


def test_every_action_on_an_offer_is_tried() -> None:
    names = {one.info.name for one in registry if one.info.name.startswith("offers.")}

    of_no_offer = {"offers.create", "offers.set_deputy", "offers.end_deputy"}
    assert names - of_no_offer == ATTEMPTS.keys()


@pytest.mark.parametrize("name", ATTEMPTS)
def test_no_action_changes_a_sent_version(name: str) -> None:
    known = sent()
    before = version_card(boss(), known.pk, 1, day=TODAY)

    try:
        ATTEMPTS[name](known, known.version)
    except errors.OfferFrozenError, OfferStateError:
        assert name in ONLY_BEFORE_SENDING
    else:
        assert name not in ONLY_BEFORE_SENDING

    assert version_card(boss(), known.pk, 1, day=TODAY) == before


def test_also_the_new_draft_leaves_the_sent_version_alone() -> None:
    known = sent()
    before = version_card(boss(), known.pk, 1, day=TODAY)
    start_version(as_(boss()), offer_id=known.pk, version=known.version)
    old_line = again(before.variants[0].lines[0])

    with pytest.raises(errors.OfferLineUnknownError):
        write(boss(), known, saying(old_line))
    write(boss(), known, saying(typed(price="1.00")))

    assert version_card(boss(), known.pk, 1, day=TODAY) == before


def test_new_version_starts_from_the_old_one_with_a_new_day() -> None:
    costs = CostsData(purchase_net=pln("60.00"), supplier="Hurtownia (przykład)", note="Pilne")
    known = sent(line=typed(costs=costs), intro="Dzień dobry", valid_until=TODAY)
    first = card(boss(), known)
    reject_offer(as_(boss()), offer_id=known.pk, version=known.version, why="Za drogo")
    known.refresh_from_db()

    start_version(as_(boss()), offer_id=known.pk, version=known.version)

    second = card(boss(), known)
    assert (second.row.state, second.row.number) == (OfferState.DRAFT, first.row.number)
    assert (second.content.number, second.content.sent_at) == (2, None)
    assert (second.content.sent_by_name, second.row.sent_by_name) == (None, None)
    assert second.content.valid_until == date(2027, 1, 28)
    assert second.content.intro == "Dzień dobry"
    assert second.rejected_because == "Za drogo"
    old, new = lines_of(first)[0], lines_of(second)[0]
    assert new.id != old.id
    assert replace(new, id=old.id) == old
    event = Event.objects.get(type="offer.version.added")
    assert event.payload == {"data": {"version": 2}}


def test_accepted_offer_wins_the_case() -> None:
    anna = seller()
    known = offer(anna, kind=OfferKind.QUICK)
    write(anna, known, saying(typed()))
    mark_sent(as_(anna), offer_id=known.pk, version=2)

    accept_offer(as_(anna), offer_id=known.pk, version=3, reason_id=why_won(), why="Termin")

    shown = card(anna, known)
    assert shown.row.state is OfferState.ACCEPTED
    assert shown.accepted_variant_id == shown.content.variants[0].id
    case = case_card(anna, known.case_id)
    assert (case.row.state, case.why) == ("WON", "Termin")
    event = Event.objects.get(type="offer.accepted")
    assert event.payload == {"data": {"version": 1, "variant_id": str(shown.accepted_variant_id)}}
    closing = Event.objects.get(type="case.closed")
    assert (closing.correlation_id, closing.actor_id) == (event.correlation_id, anna.pk)


def test_accepted_comparison_says_which_variant() -> None:
    known = compared()
    other = card(boss(), sent()).content.variants[0].id
    chosen = card(boss(), known).content.variants[1].id

    for wrong in (None, other, new_id()):
        with pytest.raises(errors.OfferVariantMissingError):
            accept_offer(
                as_(boss()), offer_id=known.pk, version=3, reason_id=why_won(), variant_id=wrong
            )
    accept_offer(as_(boss()), offer_id=known.pk, version=3, reason_id=why_won(), variant_id=chosen)

    assert card(boss(), known).accepted_variant_id == chosen


def test_offer_is_not_accepted_when_the_case_cannot_be_won() -> None:
    """Both change or neither does."""
    untaken = offer_in(new_case().pk)
    write(boss(), untaken, saying(typed()))
    mark_sent(as_(boss()), offer_id=untaken.pk, version=2)
    known = sent()

    with pytest.raises(CaseNotTakenError):
        accept_offer(as_(boss()), offer_id=untaken.pk, version=3, reason_id=why_won())
    for wrong in (why_lost(), new_id()):
        with pytest.raises(InvalidOutcomeReasonError):
            accept_offer(as_(boss()), offer_id=known.pk, version=3, reason_id=wrong)

    assert (state_of(untaken), state_of(known)) == (OfferState.SENT, OfferState.SENT)
    assert not Event.objects.filter(type__in=["offer.accepted", "case.closed"]).exists()


def test_offer_counts_until_the_end_of_its_last_day() -> None:
    late, known = sent(valid_until=TODAY), sent(valid_until=TODAY)
    evening, midnight = (
        replace(as_(boss()), clock=FixedClock(datetime.fromisoformat(f"2027-01-{moment}+01:00")))
        for moment in ("14T23:59:00", "15T00:00:00")
    )

    accept_offer(evening, offer_id=known.pk, version=3, reason_id=why_won())
    with pytest.raises(errors.OfferOutdatedError):
        accept_offer(midnight, offer_id=late.pk, version=3, reason_id=why_won())


def test_rejected_offer_leaves_the_case_open() -> None:
    known = sent()

    reject_offer(as_(boss()), offer_id=known.pk, version=3, why="Za drogo")

    shown = card(boss(), known)
    assert (shown.row.state, shown.rejected_because) == (OfferState.REJECTED, "Za drogo")
    assert case_card(boss(), known.case_id).row.state == "OPEN"
    assert Event.objects.get(type="offer.rejected").payload == {"data": {"version": 1}}


def test_only_sent_offers_past_their_day_expire() -> None:
    past, today, draft = sent(valid_until=TODAY), sent(), offer()
    write(boss(), draft, saying(typed(), valid_until=TODAY))
    tomorrow = TODAY + timedelta(days=1)

    assert outdated_offers(TODAY) == []
    assert outdated_offers(tomorrow) == [past.pk]
    with pytest.raises(errors.OfferStillValidError):
        expire_offer(night("2027-01-14T23:00:00+01:00"), offer_id=past.pk)
    expire_offer(night("2027-01-15T03:00:00+01:00"), offer_id=past.pk)

    assert (state_of(past), state_of(today)) == (OfferState.EXPIRED, OfferState.SENT)
    assert outdated_offers(tomorrow) == []
    with pytest.raises(OfferStateError):
        expire_offer(night(), offer_id=past.pk)


def test_copy_for_another_customer_takes_the_goods_and_not_the_words() -> None:
    costs = CostsData(purchase_net=pln("60.00"), supplier="Hurtownia (przykład)", note="Dla Anny")
    source = offer()
    lines = (typed(costs=costs), typed("Tak jak ustaliła pani Anna", kind=LineKind.TEXT))
    write(boss(), source, saying(*lines, intro="Pani Anno", terms="Termin 7 dni"))
    case = led_by(boss(), customer_id=customer(kind="PERSON").pk)

    copy_id = copy_offer(as_(boss()), offer_id=source.pk, case_id=case.pk)

    copy = offer_card(boss(), copy_id, day=TODAY)
    assert (copy.row.state, copy.content.number, copy.row.version) == (OfferState.DRAFT, 1, 1)
    assert copy.row.number != source.number
    assert copy.row.case is not None
    assert (copy.row.case.id, copy.content.terms, copy.content.intro) == (
        case.pk,
        "Termin 7 dni",
        "",
    )
    # A private person, so the gross price is the exact one.
    assert (copy.content.basis, copy.row.gross) == (Basis.GROSS, Decimal("123.00"))
    (line,) = lines_of(copy)
    kept = line.costs
    assert kept is not None
    assert (kept.purchase_net, kept.supplier, kept.note) == (
        Decimal("60.00"),
        "Hurtownia (przykład)",
        "",
    )
    event = Event.objects.filter(type="offer.created").order_by("id").last()
    assert event is not None
    assert event.payload["data"] == {"copied_from": str(source.pk)}


@pytest.mark.parametrize("name", ["offers.start_version", "offers.accept"])
def test_closed_case_stops_the_offer(name: str) -> None:
    known, over = sent(), closed(boss())
    Offer.objects.filter(pk=known.pk).update(case_id=over.pk)

    with pytest.raises(errors.OfferCaseClosedError):
        ATTEMPTS[name](known, 3)


# A line has a version of its own; the others change nothing that somebody else is writing.
WITHOUT_VERSION = {
    "offers.remind_sending",
    "offers.remind_ending",
    "offers.save_line",
    "offers.add_line",
    "offers.remove_line",
    "offers.take",
    "offers.join",
    "offers.hand_over",
    "offers.comment",
    "offers.copy",
    "offers.expire",
    "offers.keep_pdf",
    "offers.send_mail",
    "offers.deliver_mail",
    "offers.give_up_mail",
    "offers.make_link",
    "offers.note_opening",
    "offers.set_answer_due",
    "offers.remind_decision",
    "offers.note_unapproved_seen",
}


@pytest.mark.parametrize("name", sorted(ATTEMPTS.keys() - WITHOUT_VERSION))
def test_older_screen_changes_nothing(name: str) -> None:
    known = sent()

    with pytest.raises(errors.OfferChangedError):
        ATTEMPTS[name](known, 2)

    assert state_of(known) is OfferState.SENT


def test_accepted_offer_is_the_end() -> None:
    known = sent()
    accept_offer(as_(boss()), offer_id=known.pk, version=3, reason_id=why_won())

    for name in ("offers.accept", "offers.reject", "offers.start_version", "offers.expire"):
        with pytest.raises(OfferStateError):
            ATTEMPTS[name](known, 4)
    with pytest.raises(errors.OfferFrozenError):
        preview(boss(), known.pk, saying(), day=TODAY)

    assert OfferVersion.objects.filter(offer=known).count() == 1


def test_catalog_does_not_reach_a_sent_offer() -> None:
    thing = priced("100.00")
    known = sent(line=copied(thing.pk))
    before = card(boss(), known)

    change(thing, name="Inna kamera")
    new_price(thing, "250.00")

    assert card(boss(), known) == before


def test_offer_of_a_closed_case_is_not_sent() -> None:
    known, over = written(), closed(boss())
    Offer.objects.filter(pk=known.pk).update(case_id=over.pk)

    with pytest.raises(errors.OfferCaseClosedError):
        mark_sent(as_(boss()), offer_id=known.pk, version=2)


def with_customer(name: str = "Hotel (przykład)", **fields: Any) -> Offer:
    known = offer_in(led_by(boss(), customer_id=customer(name).pk).pk)
    write(boss(), known, saying(typed(), **fields))
    return known


def test_offer_is_not_sent_when_the_case_has_got_another_customer() -> None:
    known, school = with_customer(), customer("Szkoła (przykład)")
    hotel = known.customer_id
    give_customer(known.case_id, school.pk)

    with pytest.raises(errors.OfferCustomerChangedError):
        mark_sent(as_(boss()), offer_id=known.pk, version=2)

    known.refresh_from_db()
    assert (known.state, known.customer_id) == (OfferState.DRAFT, hotel)


def test_every_version_keeps_the_customer_who_got_it() -> None:
    costs = CostsData(purchase_net=pln("60.00"), note="Lubi rabaty")
    known = with_customer(intro="Panie Janie", terms="Termin 7 dni")
    hotel, school = known.customer_id, customer("Szkoła (przykład)")
    lines = (typed(costs=costs), typed("Jak ustalił pan Jan", kind=LineKind.TEXT))
    write(boss(), known, saying(*lines, intro="Panie Janie", terms="Termin 7 dni"))
    mark_sent(as_(boss()), offer_id=known.pk, version=3)
    give_customer(known.case_id, school.pk)

    start_version(as_(boss()), offer_id=known.pk, version=4)

    first, second = (version_card(boss(), known.pk, one, day=TODAY) for one in (1, 2))
    assert first.customer is not None
    assert second.customer is not None
    assert (first.customer.id, second.customer.id) == (hotel, school.pk)
    assert (first.intro, second.intro, second.terms) == ("Panie Janie", "", "Termin 7 dni")
    (line,) = second.variants[0].lines
    assert (line.name, line.costs.note if line.costs else None) == ("Kamera ćwiczebna", "")
    assert not card(boss(), known).customer_changed


def test_person_who_no_longer_prepares_offers_does_not_sign_a_new_one() -> None:
    anna = seller()
    draft = written()
    write(boss(), draft, saying(typed(), issuer_id=anna.pk))
    known = sent(issuer_id=anna.pk)
    StaffUser.objects.filter(pk=anna.pk).update(role=Role.TIME_ONLY)

    with pytest.raises(errors.OfferIssuerError):
        mark_sent(as_(boss()), offer_id=draft.pk, version=3)
    start_version(as_(boss()), offer_id=known.pk, version=3)

    assert card(boss(), known).content.issuer_id == boss().pk
    assert version_card(boss(), known.pk, 1, day=TODAY).issuer_id == anna.pk


def test_new_version_keeps_the_person_who_signs() -> None:
    anna = seller()
    known = sent(issuer_id=anna.pk)

    start_version(as_(boss()), offer_id=known.pk, version=3)

    assert card(boss(), known).content.issuer_id == anna.pk


def test_button_pressed_twice_makes_one_new_version() -> None:
    known, once = sent(), as_(boss(), key="k1")

    for _ in range(2):
        start_version(once, offer_id=known.pk, version=3)

    assert OfferVersion.objects.filter(offer=known).count() == 2


def test_case_is_not_won_with_an_offer_that_somebody_else_got() -> None:
    known, school = with_customer(), customer("Szkoła (przykład)")
    mark_sent(as_(boss()), offer_id=known.pk, version=2)
    give_customer(known.case_id, school.pk)

    with pytest.raises(errors.OfferCustomerChangedError):
        accept_offer(as_(boss()), offer_id=known.pk, version=3, reason_id=why_won())

    assert state_of(known) is OfferState.SENT
    assert case_card(boss(), known.case_id).row.state == "OPEN"


def test_customer_who_gives_a_name_after_getting_the_offer_may_take_it() -> None:
    """At the counter the offer comes first and the card of the customer later."""
    known = sent()
    give_customer(known.case_id, customer("Jan Testowy", kind="PERSON").pk)

    accept_offer(as_(boss()), offer_id=known.pk, version=3, reason_id=why_won())

    assert state_of(known) is OfferState.ACCEPTED
