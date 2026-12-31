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
    copy_offer,
    edit_offer,
    expire_offer,
    mark_sent,
    reject_offer,
    start_version,
)
from apps.offers.application.dto import CostsData, VariantData
from apps.offers.application.expiring import outdated_offers
from apps.offers.application.queries import offer_card, preview, version_card
from apps.offers.domain.content import Layout, LineKind
from apps.offers.domain.pricing import Basis
from apps.offers.domain.states import OfferKind, OfferState, OfferStateError
from apps.offers.models import Offer, OfferVersion
from apps.offers.tests.builders import (
    again,
    card,
    copied,
    lines_of,
    offer,
    offer_in,
    saying,
    sent,
    typed,
    write,
)
from core.actions.application.context import Context
from core.actions.registry import registry
from core.calendar.clock import FixedClock
from core.domain.ids import new_id
from core.events.domain.actor import Actor
from core.events.models import Event
from core.permissions.application.access import AccessDeniedError
from tests.company import as_, boss, customer, seller
from tests.goods import TODAY, change, new_price, pln, priced
from tests.work import closed, led_by, new_case, why_lost, why_won

pytestmark = pytest.mark.django_db
TWO = Layout.COMPARISON
LATER = "2027-02-20T09:00:00+01:00"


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
    assert (event.case_id, event.payload) == (known.case_id, {"data": {"version": 1}})


def test_full_offer_waits_for_the_owner_of_the_company_and_a_quick_one_does_not() -> None:
    """Until step 1.15 brings approvals, nothing goes out without them."""
    anna = seller()
    full, quick = offer(anna), offer(anna, kind=OfferKind.QUICK)
    for known in (full, quick):
        write(anna, known, saying(typed()))

    with pytest.raises(AccessDeniedError):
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
ATTEMPTS: dict[str, Callable[[Offer, int], object]] = {
    "offers.edit_version": lambda one, seen: edit_offer(
        as_(boss()), offer_id=one.pk, version=seen, content=saying(typed(price="1.00"))
    ),
    "offers.mark_sent": lambda one, seen: mark_sent(as_(boss()), offer_id=one.pk, version=seen),
    "offers.copy": lambda one, _seen: copy_offer(
        as_(boss()), offer_id=one.pk, case_id=led_by(boss()).pk
    ),
    "offers.accept": lambda one, seen: accept_offer(
        as_(boss()), offer_id=one.pk, version=seen, reason_id=why_won()
    ),
    "offers.reject": lambda one, seen: reject_offer(as_(boss()), offer_id=one.pk, version=seen),
    "offers.expire": lambda one, _seen: expire_offer(night(), offer_id=one.pk),
    "offers.start_version": lambda one, seen: start_version(
        as_(boss()), offer_id=one.pk, version=seen
    ),
}


def test_every_action_on_an_offer_is_tried() -> None:
    names = {one.info.name for one in registry if one.info.name.startswith("offers.")}

    assert names - {"offers.create"} == ATTEMPTS.keys()


@pytest.mark.parametrize("name", ATTEMPTS)
def test_no_action_changes_a_sent_version(name: str) -> None:
    known = sent()
    before = version_card(boss(), known.pk, 1, day=TODAY)

    try:
        ATTEMPTS[name](known, known.version)
    except errors.OfferFrozenError, OfferStateError:
        assert name in {"offers.edit_version", "offers.mark_sent"}
    else:
        assert name not in {"offers.edit_version", "offers.mark_sent"}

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
    source = sent(line=typed(costs=costs), intro="Pani Anno", terms="Termin 7 dni")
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
    kept = lines_of(copy)[0].costs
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


@pytest.mark.parametrize("name", sorted(ATTEMPTS.keys() - {"offers.copy", "offers.expire"}))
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
