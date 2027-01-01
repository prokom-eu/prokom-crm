"""A full offer goes through the owner of the company: KA 2, 6 and 7 of step 1.15."""

from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from functools import partial

import pytest
import time_machine

from apps.offers.application import commands, errors
from apps.offers.application.changes import OF_LINE, OF_PAGE
from apps.offers.application.commands import edit_offer, mark_sent, start_version
from apps.offers.application.dto import CostsData, LineData, OfferCard, VersionData
from apps.offers.application.queries import decided_by_deputies, deputies, preview
from apps.offers.domain.approval import Change, Decision
from apps.offers.domain.content import Block, LineKind
from apps.offers.domain.pricing import Basis
from apps.offers.domain.states import OfferKind, OfferState, OfferStateError
from apps.offers.models import Approval, Offer, OfferLine, OfferVersion
from apps.offers.tests.api import Panel
from apps.offers.tests.builders import (
    again,
    approved,
    card,
    lines_of,
    offer,
    saying,
    sent,
    typed,
    waiting,
    write,
    written,
)
from core.auth.tests.builders import NOW, staff
from core.domain.ids import new_id
from core.events.models import Event
from core.permissions.roles import Role
from tests.company import as_, boss, customer, seller
from tests.goods import TODAY, pln
from tests.work import closed, give_customer

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def that_day() -> Iterator[None]:
    with time_machine.travel(NOW, tick=False):
        yield


COSTS = CostsData(purchase_net=pln("60.00"), supplier="Hurtownia (przykład)", note="Zapytać")


def test_offer_goes_to_the_owner_and_comes_back_approved() -> None:
    anna = seller()
    known = waiting(anna)
    asked = card(anna, known)
    assert (asked.row.state, asked.may_approve) == (OfferState.WAITING, False)
    assert asked.approval is not None
    assert (asked.approval.decision, asked.approval.asked_by_name) == (None, anna.full_name)
    assert card(boss(), known).may_approve

    commands.approve_offer(as_(boss()), offer_id=known.pk, version=3)
    mark_sent(as_(anna), offer_id=known.pk, version=4)

    shown = card(anna, known)
    assert shown.row.state is OfferState.SENT
    assert shown.approval is not None
    assert (shown.approval.decision, shown.approval.decided_by_name, shown.approval.as_deputy) == (
        Decision.APPROVED,
        boss().full_name,
        False,
    )
    events = Event.objects.filter(subject_id=known.pk).order_by("id").values_list("type", flat=True)
    assert [*events][-3:] == ["offer.approval.asked", "offer.approved", "offer.version.sent"]
    assert Event.objects.get(type="offer.version.sent").payload["data"]["approval"] == "APPROVED"


def test_owner_approves_and_sends_with_one_click_also_pressed_twice() -> None:
    known, once = waiting(), as_(boss(), key="k1")

    for _ in range(2):
        commands.approve_and_send(once, offer_id=known.pk, version=3)

    shown = card(boss(), known)
    assert (shown.row.state, shown.content.sent_by_name) == (OfferState.SENT, boss().full_name)
    assert Event.objects.filter(type="offer.version.sent").count() == 1


def test_owner_who_sends_a_draft_agrees_by_it() -> None:
    known = sent()

    approval = Approval.objects.get(version__offer=known)

    assert (approval.decision, approval.asked_by, approval.decided_by) == (
        Decision.APPROVED,
        boss(),
        boss(),
    )
    assert Event.objects.get(type="offer.version.sent").payload["data"]["approval"] == "BY_SENDER"


@pytest.mark.parametrize("note", ["", "   "])
def test_returned_offer_says_what_to_correct(note: str) -> None:
    known = waiting()
    with pytest.raises(errors.OfferNoteMissingError):
        commands.return_offer(as_(boss()), offer_id=known.pk, version=3, note=note)

    commands.return_offer(as_(boss()), offer_id=known.pk, version=3, note="Dolicz dojazd")

    shown = card(seller(), known)
    assert shown.row.state is OfferState.DRAFT
    assert shown.approval is not None
    assert (shown.approval.decision, shown.approval.note) == (Decision.RETURNED, "Dolicz dojazd")
    event = Event.objects.get(type="offer.returned")
    assert event.payload["data"] == {"version": 1, "as_deputy": False}


def test_team_does_not_write_while_the_owner_reads_and_the_owner_may() -> None:
    known, anna = waiting(), seller()
    content = saying(typed(price="90.00"))

    with pytest.raises(errors.OfferWaitingError):
        edit_offer(as_(anna), offer_id=known.pk, version=3, content=content)
    with pytest.raises(errors.OfferWaitingError):
        preview(anna, known.pk, content, day=TODAY)
    corrected = write(boss(), known, content)

    assert (corrected.row.state, corrected.row.net) == (OfferState.WAITING, Decimal("90.00"))


def test_team_takes_the_offer_back_and_asks_again() -> None:
    known, anna = waiting(), seller()
    commands.hand_over(as_(boss()), offer_id=known.pk, person_id=anna.pk)

    commands.withdraw_approval(as_(anna), offer_id=known.pk, version=3)
    write(anna, known, saying(typed(price="90.00")))
    commands.ask_approval(as_(anna), offer_id=known.pk, version=5)

    decisions = Approval.objects.order_by("asked_at", "pk").values_list("decision", flat=True)
    assert [*decisions] == [Decision.WITHDRAWN, ""]


def _priced(card: OfferCard, **changes: object) -> VersionData:
    return saying(again(lines_of(card)[0], **changes), terms="Termin 7 dni")


CHANGES: dict[str, tuple[Callable[[OfferCard], VersionData], list[Change]]] = {
    "price": (lambda one: _priced(one, unit_price=pln("99.00")), [Change.PRICES]),
    "discount": (lambda one: _priced(one, discount_percent=Decimal(5)), [Change.DISCOUNT]),
    "quantity": (lambda one: _priced(one, quantity=Decimal(2)), [Change.LINES]),
    "name": (lambda one: _priced(one, name="Inna kamera"), [Change.LINES]),
    "cost": (
        lambda one: _priced(one, costs=replace(COSTS, purchase_net=pln("61.00"))),
        [Change.COSTS],
    ),
    "another line": (
        lambda one: saying(
            again(lines_of(one)[0]), typed("Dojazd", price="10.00"), terms="Termin 7 dni"
        ),
        [Change.LINES],
    ),
    "no line": (lambda _one: saying(terms="Termin 7 dni"), [Change.LINES]),
    "validity": (
        lambda one: replace(_priced(one), valid_until=TODAY + timedelta(days=1)),
        [Change.VALIDITY],
    ),
    "terms": (lambda one: replace(_priced(one), terms="Termin 14 dni"), [Change.TERMS]),
    "basis": (lambda one: replace(_priced(one), basis=Basis.GROSS), [Change.PRICES]),
    "words": (
        lambda one: replace(_priced(one, unit_price=pln("99.00")), intro="Dzień dobry"),
        [Change.PRICES, Change.PAGE],
    ),
}


@pytest.mark.parametrize("name", CHANGES)
def test_change_after_the_approval_undoes_it_and_says_what_has_changed(name: str) -> None:
    known, anna = approved(None, typed(costs=COSTS), terms="Termin 7 dni"), seller()
    content, expected = CHANGES[name][0](card(anna, known)), CHANGES[name][1]

    changed = write(anna, known, content)

    assert changed.row.state is OfferState.DRAFT
    assert changed.approval is not None
    assert (changed.approval.decision, changed.approval.undone_by_name) == (
        Decision.APPROVED,
        anna.full_name,
    )
    assert [*changed.approval.changed] == expected
    event = Event.objects.filter(type="offer.version.changed").order_by("id").last()
    assert event is not None
    assert event.payload["data"] == {
        "version": 1,
        "undone": expected,
        "approved_by": str(boss().pk),
    }


@pytest.mark.parametrize(
    "costs",
    [None, replace(COSTS, note="Jest odpowiedź"), replace(COSTS, is_checked=True)],
    ids=["nothing", "note", "checked cost"],
)
def test_note_of_the_team_leaves_the_approval_alone(costs: CostsData | None) -> None:
    known, anna = approved(None, typed(costs=COSTS), terms="Termin 7 dni"), seller()

    kept = write(anna, known, _priced(card(anna, known), costs=costs))

    assert kept.row.state is OfferState.APPROVED
    assert kept.approval is not None
    assert (kept.approval.undone_at, kept.approval.changed) == (None, ())
    mark_sent(as_(anna), offer_id=known.pk, version=5)


def test_offer_for_another_customer_needs_another_approval() -> None:
    known = approved()
    give_customer(known.case_id, customer("Szkoła (przykład)").pk)
    content = saying(again(lines_of(card(boss(), known))[0]))

    edit_offer(
        as_(boss()), offer_id=known.pk, version=4, content=content, takes_customer_of_case=True
    )

    assert Approval.objects.get().changed == [Change.CUSTOMER]


def test_every_field_of_an_offer_either_counts_or_is_known_not_to() -> None:
    """A new field has to say which, or an approved offer could change behind the owner's back."""
    of_page = {"id", "offer_id", "number", "created_at", "customer_id", "sent_at", "sent_by_id"}
    # Written only while sending.
    of_page |= {"issuer_name", "buyer_name", "buyer_nip", "buyer_address"}
    # Sums follow from the rest. The note is for the team, the day and the source of a cost say
    # only how fresh it is.
    of_line = {"id", "variant_id", "version", "unit_net", "unit_gross", "value"} | {
        "internal_note",
        "purchase_since",
        "purchase_source",
    }

    assert {one.attname for one in OfferVersion._meta.concrete_fields} - of_page == OF_PAGE.keys()
    assert {one.attname for one in OfferLine._meta.concrete_fields} - of_line == OF_LINE.keys()


def test_offer_that_could_not_be_sent_does_not_go_to_the_owner() -> None:
    empty, quick, over = offer(), offer(kind=OfferKind.QUICK), written()
    Offer.objects.filter(pk=over.pk).update(case_id=closed(boss()).pk)

    with pytest.raises(errors.OfferEmptyError):
        commands.ask_approval(as_(boss()), offer_id=empty.pk, version=1)
    with pytest.raises(errors.OfferNeedsNoApprovalError):
        commands.ask_approval(as_(boss()), offer_id=quick.pk, version=1)
    with pytest.raises(errors.OfferCaseClosedError):
        commands.ask_approval(as_(boss()), offer_id=over.pk, version=2)


@pytest.mark.parametrize("prepared", [written, approved, sent])
def test_decision_is_only_about_a_waiting_offer(prepared: Callable[[], Offer]) -> None:
    known = prepared()

    for decide in (
        commands.approve_offer,
        commands.approve_and_send,
        commands.withdraw_approval,
        partial(commands.return_offer, note="Źle"),
    ):
        with pytest.raises(OfferStateError):
            decide(as_(boss()), offer_id=known.pk, version=known.version)


@pytest.mark.parametrize("prepared", [written, waiting, approved])
def test_offer_that_nobody_got_needs_no_new_version(prepared: Callable[[], Offer]) -> None:
    known = prepared()

    with pytest.raises(OfferStateError):
        start_version(as_(boss()), offer_id=known.pk, version=known.version)


def test_owner_finds_what_the_deputy_has_decided() -> None:
    anna = seller()
    commands.set_deputy(as_(boss()), person_id=anna.pk, last_day=TODAY)
    (now,) = deputies(boss(), day=TODAY)
    assert (now.person_id, now.last_day, now.set_by_name) == (anna.pk, TODAY, boss().full_name)
    known, other = waiting(), waiting()
    commands.approve_offer(as_(anna), offer_id=known.pk, version=3)
    commands.approve_offer(as_(boss()), offer_id=other.pk, version=3)

    (found,) = decided_by_deputies(boss())

    assert (found.offer.number, found.approval.decided_by_name) == (known.number, anna.full_name)
    assert deputies(boss(), day=TODAY + timedelta(days=1)) == []


def test_deputy_has_to_be_somebody_who_prepares_offers() -> None:
    disabled = staff("dawny@example.test", is_active=False)
    for person_id in (
        staff("lada@example.test", role=Role.SHOP).pk,
        disabled.pk,
        boss().pk,
        new_id(),
    ):
        with pytest.raises(errors.DeputyError):
            commands.set_deputy(as_(boss()), person_id=person_id, last_day=TODAY)


@pytest.mark.parametrize("days", [-1, 61])
def test_deputy_stands_in_for_a_short_time(days: int) -> None:
    with pytest.raises(errors.DeputyDaysError):
        commands.set_deputy(
            as_(boss()), person_id=seller().pk, last_day=TODAY + timedelta(days=days)
        )


def test_nobody_ends_a_deputy_that_is_not_there() -> None:
    with pytest.raises(errors.DeputyMissingError):
        commands.end_deputy(as_(boss()), deputy_id=new_id())


def test_cheaper_way_shows_only_when_somebody_turns_it_on() -> None:
    known = offer()
    assert Block.CHEAPER_WAY not in card(boss(), known).content.blocks

    shown = write(
        boss(), known, saying(typed(), cheaper_way="Wystarczy naprawa", blocks=frozenset(Block))
    )

    assert shown.content.cheaper_way == "Wystarczy naprawa"
    assert Block.CHEAPER_WAY in shown.content.blocks


def test_text_line_counts_like_any_other() -> None:
    line: LineData = typed("Uwaga", kind=LineKind.TEXT)
    known = approved(None, typed(), line)
    kept = [again(one) for one in lines_of(card(boss(), known))]

    changed = write(boss(), known, saying(kept[0], replace(kept[1], name="Inna uwaga")))

    assert changed.approval is not None
    assert changed.approval.changed == (Change.LINES,)


def test_offer_goes_to_the_owner_and_back_through_the_api() -> None:
    anna = seller()
    known = offer(anna)
    commands.hand_over(as_(boss()), offer_id=known.pk, person_id=anna.pk)
    write(anna, known, saying(typed()))
    address, team, owner = f"/{known.pk}/approval", Panel(anna), Panel(boss())

    asked = team.ask("post", address, {"version": 2}, key="k1")
    refused = team.ask("post", f"{address}/approve", {"version": 3})
    returned = owner.ask("post", f"{address}/return", {"version": 3, "note": "Dolicz dojazd"})
    late = owner.ask("post", f"{address}/approve", {"version": 3})
    team.ask("post", address, {"version": 4}, key="k2")
    taken_back = team.ask("post", f"{address}/withdraw", {"version": 5})
    team.ask("post", address, {"version": 6}, key="k3")
    approved_now = owner.ask("post", f"{address}/approve", {"version": 7})
    out = team.ask("post", f"/{known.pk}/sent", {"version": 8}, key="k4")

    assert asked.json()["approval"]["decision"] is None
    assert (refused.status_code, refused.json()["code"]) == (403, "access_denied")
    assert returned.json()["approval"]["note"] == "Dolicz dojazd"
    assert (late.status_code, late.json()["current"]["row"]["state"]) == (409, "DRAFT")
    assert taken_back.json()["approval"]["decision"] == "WITHDRAWN"
    assert approved_now.json()["row"]["state"] == "APPROVED"
    assert (out.status_code, out.json()["row"]["state"]) == (200, "SENT")


def test_deputy_is_set_and_ended_through_the_api() -> None:
    anna, owner, known = seller(), Panel(boss()), waiting()

    (one,) = owner.ask(
        "post", "/deputies", {"person_id": str(anna.pk), "last_day": "2027-01-14"}, key="k1"
    ).json()
    decided = Panel(anna).ask("post", f"/{known.pk}/approval/send", {"version": 3}, key="k2")
    ended = owner.ask("post", f"/deputies/{one['id']}/end")

    assert (one["person_id"], one["last_day"]) == (str(anna.pk), "2027-01-14")
    assert (decided.status_code, decided.json()["row"]["state"]) == (200, "SENT")
    assert owner.read("/deputies/decisions").json()[0]["offer"]["number"] == known.number
    assert (ended.status_code, owner.read("/deputies").json()) == (204, [])
