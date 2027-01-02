"""A full offer reaches nobody before the owner of the company agrees (KA 1 and 2 of step 1.15)."""

import ast
from collections.abc import Callable, Iterator
from dataclasses import asdict, replace
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID

import pytest
import time_machine

from apps.offers.application import commands, errors
from apps.offers.application.commands import mark_sent, start_version
from apps.offers.application.leaving import require_ready_for_customer
from apps.offers.application.queries import deputies
from apps.offers.application.writing import offer_for_change
from apps.offers.domain.approval import WayOut
from apps.offers.domain.states import OfferKind, OfferState
from apps.offers.models import Offer, OfferLink, OfferMail, OfferVersion
from apps.offers.tests.api import Panel
from apps.offers.tests.builders import (
    approved,
    card,
    letter,
    offer,
    saying,
    sent,
    typed,
    waiting,
    without_owner,
    write,
    written,
)
from core.actions.application.context import Context, HumanOnlyError
from core.actions.registry import registry
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW, staff
from core.calendar.clock import FixedClock
from core.events.domain.actor import Actor
from core.notifications.models import Notification
from core.permissions.application.access import AccessDeniedError
from core.permissions.roles import Role
from tests.company import as_, boss, seller
from tests.events import deliver_twice
from tests.goods import TODAY

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def that_day() -> Iterator[None]:
    with time_machine.travel(NOW, tick=False):
        yield


OFFERS = Path(__file__).parents[2] / "apps" / "offers"
DECISIONS: dict[str, Callable[..., None]] = {
    "offers.approve": commands.approve_offer,
    "offers.approve_and_send": commands.approve_and_send,
}


def newest(known: Offer) -> OfferVersion:
    return known.versions.order_by("-number")[0]


def at(user: StaffUser, moment: str) -> Context:
    return replace(as_(user), clock=FixedClock(datetime.fromisoformat(moment)))


@pytest.mark.parametrize("way", WayOut)
@pytest.mark.parametrize("prepared", [written, waiting])
def test_nothing_goes_out_before_the_approval(way: WayOut, prepared: object) -> None:
    known = prepared()  # type: ignore[operator]  # why: one of two builders

    with pytest.raises(errors.OfferNotApprovedError):
        require_ready_for_customer(newest(known), way)


@pytest.mark.parametrize("way", WayOut)
def test_after_the_approval_every_way_is_open_and_a_change_closes_it(way: WayOut) -> None:
    known = approved()
    require_ready_for_customer(newest(known), way)

    write(boss(), known, saying(typed(price="99.00")))

    with pytest.raises(errors.OfferNotApprovedError):
        require_ready_for_customer(newest(known), way)


@pytest.mark.parametrize("way", WayOut)
def test_approval_of_one_version_says_nothing_about_the_next(way: WayOut) -> None:
    known = sent()
    start_version(as_(boss()), offer_id=known.pk, version=3)

    require_ready_for_customer(known.versions.get(number=1), way)
    with pytest.raises(errors.OfferNotApprovedError):
        require_ready_for_customer(known.versions.get(number=2), way)


@pytest.mark.parametrize("way", WayOut)
def test_version_sent_without_the_owner_is_open_and_the_next_one_is_not(way: WayOut) -> None:
    known = without_owner()
    start_version(as_(boss()), offer_id=known.pk, version=4)

    require_ready_for_customer(known.versions.get(number=1), way)
    with pytest.raises(errors.OfferNotApprovedError):
        require_ready_for_customer(known.versions.get(number=2), way)


@pytest.mark.parametrize("prepared", [written, waiting])
def test_seller_gets_a_refusal_from_the_api(prepared: object) -> None:
    known = prepared()  # type: ignore[operator]  # why: one of two builders

    refusal = Panel(seller()).ask("post", f"/{known.pk}/sent", {"version": known.version}, key="k1")

    assert (refusal.status_code, refusal.json()["code"]) == (409, "offer_not_approved")
    known.refresh_from_db()
    assert known.state != OfferState.SENT


def pdf_refusal(panel: Panel, known: Offer, number: int = 1) -> str:
    answer = panel.ask("get", f"/{known.pk}/versions/{number}/pdf")
    assert answer.status_code == 409
    return str(answer.json()["code"])


@pytest.mark.parametrize("prepared", [written, waiting])
def test_api_gives_no_clean_pdf_before_the_approval(prepared: object) -> None:
    known = prepared()  # type: ignore[operator]  # why: one of two builders
    panel = Panel(boss())

    assert pdf_refusal(panel, known) == "offer_not_approved"
    assert panel.ask("get", f"/{known.pk}/versions/1/draft-pdf").status_code == 200


def link_refusal(panel: Panel, known: Offer, number: int = 1) -> str:
    answer = panel.ask("post", f"/{known.pk}/versions/{number}/link", {})
    assert answer.status_code == 409
    return str(answer.json()["code"])


@pytest.mark.parametrize("prepared", [written, waiting])
def test_api_gives_no_link_before_the_approval(prepared: object) -> None:
    known = prepared()  # type: ignore[operator]  # why: one of two builders

    assert link_refusal(Panel(boss()), known) == "offer_not_approved"
    assert not OfferLink.objects.exists()


def test_link_waits_until_the_offer_goes_out_and_the_next_version_has_its_own() -> None:
    changed, renewed, panel = approved(), sent(), Panel(boss())
    assert link_refusal(panel, changed) == "offer_not_sent"

    write(boss(), changed, saying(typed(price="99.00")))
    start_version(as_(boss()), offer_id=renewed.pk, version=3)

    assert link_refusal(panel, changed) == "offer_not_approved"
    assert link_refusal(panel, renewed, number=2) == "offer_not_approved"
    assert OfferLink.objects.get().version.number == 1


@pytest.mark.parametrize("prepared", [written, waiting, approved])
def test_api_mails_no_offer_that_has_not_gone_out(prepared: object) -> None:
    """KA 4. And an offer without the approval does not go out because of a mail."""
    known = prepared()  # type: ignore[operator]  # why: one of three builders
    panel, mail = Panel(seller()), asdict(letter())
    is_ready = known.state == OfferState.APPROVED

    alone = panel.ask("post", f"/{known.pk}/versions/1/mail", mail, key="k1")
    assert alone.status_code == 409
    assert alone.json()["code"] == ("offer_not_sent" if is_ready else "offer_not_approved")
    seen = {"version": known.version, "mail": mail}
    together = panel.ask("post", f"/{known.pk}/sent", seen, key="k2")

    assert together.status_code == (200 if is_ready else 409)
    assert OfferMail.objects.exists() == is_ready


def test_change_of_an_approved_offer_and_a_new_version_close_the_door_again() -> None:
    changed, renewed = approved(), sent()
    write(boss(), changed, saying(typed(price="99.00")))
    start_version(as_(boss()), offer_id=renewed.pk, version=3)

    panel = Panel(boss())
    assert pdf_refusal(panel, changed) == "offer_not_approved"
    assert pdf_refusal(panel, renewed, number=2) == "offer_not_approved"
    assert panel.ask("get", f"/{renewed.pk}/versions/1/pdf").status_code == 200


def test_quick_offer_at_the_counter_waits_for_nobody() -> None:
    anna = seller()
    known = offer(anna, kind=OfferKind.QUICK)
    write(anna, known, saying(typed()))

    mark_sent(as_(anna), offer_id=known.pk, version=2)

    known.refresh_from_db()
    assert known.state == OfferState.SENT


def test_only_one_place_marks_a_version_as_sent() -> None:
    """And it asks at the door first."""
    places = []
    for path in sorted(OFFERS.rglob("*.py")):
        if "tests" in path.parts or "migrations" in path.parts:
            continue
        for function in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(function, ast.FunctionDef) and _writes_sent_at(function):
                asked = [one.id for one in ast.walk(function) if isinstance(one, ast.Name)]
                places.append((function.name, "require_ready_for_customer" in asked))

    assert places == [("_send", True)]


def _writes_sent_at(function: ast.FunctionDef) -> bool:
    others = {"VersionShown", "UnapprovedShown", "UnapprovedSend.objects.create"}
    return any(
        (
            isinstance(one, ast.Attribute)
            and one.attr == "sent_at"
            and isinstance(one.ctx, ast.Store)
        )
        or (
            isinstance(one, ast.Call)
            and ast.unparse(one.func) not in others
            and any(given.arg == "sent_at" for given in one.keywords)
        )
        for one in ast.walk(function)
    )


@pytest.mark.parametrize("name", DECISIONS)
def test_seller_does_not_approve(name: str) -> None:
    known, anna = waiting(), seller()

    with pytest.raises(AccessDeniedError):
        DECISIONS[name](as_(anna), offer_id=known.pk, version=3)
    with pytest.raises(AccessDeniedError):
        commands.return_offer(as_(anna), offer_id=known.pk, version=3, note="Źle")

    known.refresh_from_db()
    assert (known.state, known.version) == (OfferState.WAITING, 3)


@pytest.mark.parametrize("name", DECISIONS)
def test_deputy_approves_until_the_end_of_the_last_day(name: str) -> None:
    anna = seller()
    first, late = (waiting(valid_until=TODAY + timedelta(days=7)) for _ in range(2))
    commands.set_deputy(as_(boss()), person_id=anna.pk, last_day=TODAY + timedelta(days=1))

    DECISIONS[name](at(anna, "2027-01-15T23:59:00+01:00"), offer_id=first.pk, version=3)
    with pytest.raises(AccessDeniedError):
        DECISIONS[name](at(anna, "2027-01-16T00:00:00+01:00"), offer_id=late.pk, version=3)

    assert newest(first).approvals.get().as_deputy
    assert newest(late).approvals.get().decision == ""


def test_deputy_who_has_been_replaced_or_ended_does_not_approve() -> None:
    anna, piotr = seller(), seller(email="piotr@example.test")
    known = waiting()
    commands.set_deputy(as_(boss()), person_id=anna.pk, last_day=TODAY)
    known_as = commands.set_deputy(as_(boss()), person_id=piotr.pk, last_day=TODAY)

    with pytest.raises(AccessDeniedError):
        commands.approve_offer(as_(anna), offer_id=known.pk, version=3)
    commands.end_deputy(as_(boss()), deputy_id=known_as)
    with pytest.raises(AccessDeniedError):
        commands.approve_offer(as_(piotr), offer_id=known.pk, version=3)


@pytest.mark.parametrize("change", [{"is_active": False}, {"role": Role.SHOP}])
def test_deputy_of_somebody_who_may_no_longer_approve_does_not_approve(
    change: dict[str, object],
) -> None:
    """Nobody gives away a right that they do not have themselves any more."""
    anna, known = seller(), waiting()
    gone = staff("drugi-szef@example.test", role=Role.OWNER)
    commands.set_deputy(as_(gone), person_id=anna.pk, last_day=TODAY)
    StaffUser.objects.filter(pk=gone.pk).update(**change)

    with pytest.raises(AccessDeniedError):
        commands.approve_offer(as_(anna), offer_id=known.pk, version=3)

    assert deputies(boss(), day=TODAY) == []
    assert not card(anna, known).may_approve


def test_right_to_approve_is_checked_once_nobody_else_can_change_the_offer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Somebody may end the deputy while the decision waits for another save of the offer."""
    anna, known = seller(), waiting()
    pk = commands.set_deputy(as_(boss()), person_id=anna.pk, last_day=TODAY)

    def after_a_while(ctx: Context, offer_id: UUID, version: int) -> Offer:
        locked = offer_for_change(ctx, offer_id, version)
        commands.end_deputy(as_(boss()), deputy_id=pk)
        return locked

    monkeypatch.setattr(commands, "offer_for_change", after_a_while)

    with pytest.raises(AccessDeniedError):
        commands.approve_offer(as_(anna), offer_id=known.pk, version=3)


def test_deputy_needs_a_fresh_second_factor_and_ending_one_does_not() -> None:
    """A stolen session must not be enough to give away the right to approve."""
    anna = seller()
    given = {"person_id": str(anna.pk), "last_day": "2027-01-14"}
    with time_machine.travel(NOW, tick=False) as clock:
        pk = commands.set_deputy(as_(boss()), person_id=anna.pk, last_day=TODAY)
        owner = Panel(boss())
        clock.shift(timedelta(minutes=30))
        refused = owner.ask("post", "/deputies", given, key="k1")
        ended = owner.ask("post", f"/deputies/{pk}/end")

    assert (refused.status_code, refused.json()["code"]) == (403, "confirmation_required")
    assert ended.status_code == 204


def test_every_owner_and_the_deputy_learn_about_it() -> None:
    """Also whoever has set it: if it was not them, this is the only sign."""
    anna, owner = seller(), boss()
    other = staff("drugi-szef@example.test", role=Role.OWNER)

    commands.set_deputy(as_(owner), person_id=anna.pk, last_day=TODAY + timedelta(days=1))
    deliver_twice()

    told = Notification.objects.filter(source="offers.tell_deputy").select_related("recipient")
    assert {one.recipient for one in told} == {anna, owner, other}
    assert len(told) == 3
    assert {one.text for one in told} == {
        f"{anna.full_name} zatwierdza oferty do 15.01.2027 włącznie. "
        f"Zastępstwo ustawia: {owner.full_name}."
    }


def test_deputy_does_not_send_without_a_decision_of_its_own() -> None:
    """The owner reads such decisions after coming back, so there has to be one."""
    anna = seller()
    commands.set_deputy(as_(boss()), person_id=anna.pk, last_day=TODAY)
    known = written()

    with pytest.raises(errors.OfferNotApprovedError):
        mark_sent(as_(anna), offer_id=known.pk, version=2)


def test_no_machine_decides_or_sends() -> None:
    machine = Context(
        actor=Actor.automated("offers.nightly"),
        granted={"offers.edit", "offers.approve", "offers.send", "offers.send_unapproved"},
        clock=as_(boss()).clock,
    )
    known = waiting()

    for name in (
        "offers.approve",
        "offers.approve_and_send",
        "offers.mark_sent",
        "offers.send_unapproved",
    ):
        with pytest.raises(HumanOnlyError):
            registry.get(name)(machine, offer_id=known.pk, version=3)
