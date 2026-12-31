"""Two people over one offer (docs/07 §3; KA 8 and 9 of step 1.15)."""

from collections.abc import Iterator
from datetime import timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

import pytest
import time_machine

from apps.offers.application import errors
from apps.offers.application.commands import (
    add_comment,
    add_line,
    ask_approval,
    copy_offer,
    edit_offer,
    hand_over,
    join_offer,
    mark_sent,
    remove_line,
    save_line,
    set_answer_due,
    start_version,
    take_offer,
    withdraw_approval,
)
from apps.offers.application.content import MOST_LINES
from apps.offers.application.dto import CostsData, LineShown
from apps.offers.application.queries import offer_comments, offer_row
from apps.offers.domain.content import LineKind
from apps.offers.domain.states import OfferState
from apps.offers.domain.team import Part
from apps.offers.models import Offer, OfferLine, OfferMember, OfferVariant
from apps.offers.tests.api import Panel, line
from apps.offers.tests.builders import (
    again,
    approved,
    card,
    free_offer,
    line_seen,
    lines_of,
    offer,
    saying,
    sent,
    typed,
    waiting,
    without_costs,
    write,
)
from core.auth.application.accounts import disable_account
from core.auth.models import StaffUser
from core.auth.tests.builders import CLOCK, NOW, staff
from core.domain.ids import new_id
from core.domain.lines import BusinessLine
from core.events.models import Event
from core.permissions.application.access import AccessDeniedError
from core.permissions.models import AccessSwitch
from core.permissions.roles import Role
from core.permissions.switches import SwitchKind
from tests.company import as_, boss, seller
from tests.goods import pln
from tests.parallel import at_the_same_moment
from tests.work import led_by

pytestmark = pytest.mark.django_db
COSTS = CostsData(purchase_net=pln("60.00"), supplier="Hurtownia (przykład)", note="Zapytać")


@pytest.fixture(autouse=True)
def that_day() -> Iterator[None]:
    with time_machine.travel(NOW, tick=False):
        yield


def piotr() -> StaffUser:
    return seller(email="piotr@example.test")


def two_lines(*costs: CostsData) -> tuple[Offer, LineShown, LineShown]:
    known = offer()
    shown = write(
        boss(), known, saying(typed("Kamera", costs=(costs or (None,))[0]), typed("Kabel"))
    )
    camera, cable = lines_of(shown)
    return known, camera, cable


def named(known: Offer) -> list[tuple[str, int]]:
    return [(one.name, one.version) for one in lines_of(card(boss(), known))]


def id_of(shown: LineShown) -> UUID:
    assert shown.id
    return shown.id


def test_whoever_makes_an_offer_leads_it() -> None:
    known = offer()

    row = offer_row(boss(), known.pk)

    assert (row.lead_id, row.lead_name) == (boss().pk, boss().full_name)
    assert [(one.person_id, one.part) for one in card(boss(), known).members] == [
        (boss().pk, Part.LEAD)
    ]


def test_offer_left_for_others_waits_for_whoever_takes_it() -> None:
    anna, known = seller(), free_offer()
    assert offer_row(anna, known.pk).lead_name is None

    take_offer(as_(anna), offer_id=known.pk)

    assert offer_row(anna, known.pk).lead_name == anna.full_name
    event = Event.objects.get(type="offer.lead.changed")
    assert event.payload["data"] == {"person_id": str(anna.pk)}
    with pytest.raises(errors.OfferUnchangedError):
        take_offer(as_(anna), offer_id=known.pk)


def test_second_person_reads_who_was_first() -> None:
    anna, other, known = seller(), piotr(), free_offer()
    take_offer(as_(anna), offer_id=known.pk)

    late = Panel(other).ask("post", f"/{known.pk}/take")

    assert (late.status_code, late.json()["code"]) == (409, "offer_taken")
    assert late.json()["current"]["row"]["lead_name"] == anna.full_name


@pytest.mark.django_db(transaction=True)
def test_of_two_people_who_take_an_offer_at_once_one_leads() -> None:
    """KA 8."""
    people, known = [seller(), piotr()], free_offer()

    results = at_the_same_moment(
        *[lambda one=one: take_offer(as_(one), offer_id=known.pk) for one in people]
    )

    first = next(place for place, one in enumerate(results) if one is None)
    assert isinstance(results[1 - first], errors.OfferTakenError)
    assert OfferMember.objects.get().person == people[first]


def test_offer_of_somebody_who_has_left_can_be_taken() -> None:
    anna, known = seller(), offer()
    hand_over(as_(boss()), offer_id=known.pk, person_id=anna.pk)
    disable_account(anna, actor=boss(), clock=CLOCK)
    other = piotr()

    take_offer(as_(other), offer_id=known.pk)

    assert offer_row(other, known.pk).lead_id == other.pk


def _off_the_line(person: StaffUser) -> None:
    AccessSwitch.objects.filter(user=person, kind=SwitchKind.LINE).update(enabled=False)


def test_offer_of_somebody_moved_to_another_line_can_be_taken() -> None:
    anna, peter, known = seller(), piotr(), free_offer()
    take_offer(as_(anna), offer_id=known.pk)
    _off_the_line(anna)

    take_offer(as_(peter), offer_id=known.pk)

    assert offer_row(peter, known.pk).lead_id == peter.pk


def test_offer_of_somebody_moved_to_another_line_may_be_taken_back_by_the_others() -> None:
    anna, peter, known = seller(), piotr(), waiting()
    hand_over(as_(boss()), offer_id=known.pk, person_id=anna.pk)
    _off_the_line(anna)

    withdraw_approval(as_(peter), offer_id=known.pk, version=3)

    assert offer_row(peter, known.pk).state is OfferState.DRAFT


def test_deadline_that_the_owner_races_against_is_moved_only_by_the_lead_or_the_owner() -> None:
    anna, peter, known = seller(), piotr(), offer()
    hand_over(as_(boss()), offer_id=known.pk, person_id=anna.pk)
    hours = [NOW + timedelta(hours=more) for more in range(2, 6)]
    # While nobody decides yet, anybody from the line writes down what the customer has said.
    set_answer_due(as_(peter), offer_id=known.pk, answer_due_at=hours[0])
    write(anna, known, saying(typed()))
    ask_approval(as_(anna), offer_id=known.pk, version=2)

    with pytest.raises(errors.OfferNotLeadError):
        set_answer_due(as_(peter), offer_id=known.pk, answer_due_at=hours[1])
    set_answer_due(as_(anna), offer_id=known.pk, answer_due_at=hours[2])
    set_answer_due(as_(boss()), offer_id=known.pk, answer_due_at=hours[3])

    assert offer_row(anna, known.pk).answer_due_at == hours[3]


def test_helper_joins_once_and_the_lead_goes_to_a_colleague() -> None:
    anna, other, known = seller(), piotr(), free_offer()
    take_offer(as_(anna), offer_id=known.pk)
    join_offer(as_(other), offer_id=known.pk)
    with pytest.raises(errors.OfferUnchangedError):
        join_offer(as_(other), offer_id=known.pk)
    with pytest.raises(errors.OfferNotLeadError):
        hand_over(as_(other), offer_id=known.pk, person_id=other.pk)

    hand_over(as_(anna), offer_id=known.pk, person_id=other.pk)

    members = card(anna, known).members
    assert [(one.name, one.part) for one in members] == [
        (other.full_name, Part.LEAD),
        (anna.full_name, Part.HELP),
    ]
    with pytest.raises(errors.OfferUnchangedError):
        hand_over(as_(other), offer_id=known.pk, person_id=other.pk)


def test_lead_goes_only_to_somebody_who_works_with_these_offers() -> None:
    known = offer()
    other_line = seller(BusinessLine.SHOPS, email="sklep@example.test")

    for person_id in (other_line.pk, staff("lada@example.test", role=Role.SHOP).pk, new_id()):
        with pytest.raises(errors.OfferPersonError):
            hand_over(as_(boss()), offer_id=known.pk, person_id=person_id)


def test_only_the_lead_or_the_owner_takes_an_offer_back() -> None:
    """KA 7."""
    anna, other, known = seller(), piotr(), waiting()
    hand_over(as_(boss()), offer_id=known.pk, person_id=anna.pk)

    with pytest.raises(errors.OfferNotLeadError):
        withdraw_approval(as_(other), offer_id=known.pk, version=3)
    withdraw_approval(as_(anna), offer_id=known.pk, version=3)

    assert card(anna, known).row.state is OfferState.DRAFT


def test_copy_is_led_by_whoever_makes_it_and_a_new_version_changes_nothing() -> None:
    anna, known = seller(), sent()

    copy_id = copy_offer(as_(anna), offer_id=known.pk, case_id=led_by(anna).pk)
    start_version(as_(anna), offer_id=known.pk, version=3)

    assert offer_row(anna, copy_id).lead_id == anna.pk
    assert offer_row(anna, known.pk).lead_id == boss().pk


def test_two_people_change_two_lines_from_the_same_screen_and_both_stay() -> None:
    """KA 9."""
    known, camera, cable = two_lines()
    anna, other = seller(), piotr()

    save_line(
        as_(anna),
        offer_id=known.pk,
        line_version=camera.version,
        line=again(camera, quantity=Decimal(3)),
    )
    save_line(
        as_(other),
        offer_id=known.pk,
        line_version=cable.version,
        line=again(cable, unit_price=pln("20.00")),
    )

    shown = card(boss(), known)
    assert named(known) == [("Kamera", 2), ("Kabel", 2)]
    assert (shown.row.net, shown.row.gross) == (Decimal("320.00"), Decimal("393.60"))


@pytest.mark.django_db(transaction=True)
def test_two_lines_saved_at_the_same_moment_both_stay() -> None:
    """KA 9, also when both requests come at once."""
    known, camera, cable = two_lines()
    owner = boss()

    results = at_the_same_moment(
        *[
            lambda one=one, name=name: save_line(
                as_(owner),
                offer_id=known.pk,
                line_version=one.version,
                line=again(one, name=name),
            )
            for one, name in ((camera, "Kamera 2"), (cable, "Kabel 2"))
        ]
    )

    assert results == [None, None]
    assert named(known) == [("Kamera 2", 2), ("Kabel 2", 2)]


def _sent_line(shown: dict[str, Any], **changes: Any) -> dict[str, Any]:
    """What the screen of a person without costs sends back."""
    names = line().keys() | {"id"}
    return {name: value for name, value in {**shown, **changes}.items() if name in names}


def test_same_line_gives_the_second_person_both_values() -> None:
    """KA 9."""
    known, _camera, _cable = two_lines(COSTS)
    first, second = Panel(seller()), Panel(without_costs(piotr()))
    address = f"/{known.pk}/lines"
    camera = second.read(f"/{known.pk}").json()["content"]["variants"][0]["lines"][0]

    ok = first.ask(
        "put", address, {"line_version": 1, "line": _sent_line(camera, unit_price="90.00")}
    )
    late = second.ask(
        "put", address, {"line_version": 1, "line": _sent_line(camera, unit_price="80.00")}
    )

    assert ok.status_code == 200
    assert (late.status_code, late.json()["code"]) == (409, "offer_line_changed")
    said = late.json()
    assert (said["current_line"]["unit_price"], said["written_line"]["unit_price"]) == (
        "90.00",
        "80.00",
    )
    assert said["current_line"]["version"] == 2
    for secret in ("60.00", "Hurtownia", "Zapytać", "costs", "profit", "warnings"):
        assert secret not in late.content.decode()


def test_line_that_somebody_has_taken_off_is_a_conflict_without_a_value() -> None:
    known, camera, _cable = two_lines()
    panel = Panel(seller())
    remove_line(as_(boss()), offer_id=known.pk, line_id=id_of(camera), line_version=1)

    saving = panel.ask(
        "put", f"/{known.pk}/lines", {"line_version": 1, "line": line(id=str(camera.id))}
    )
    removing = panel.ask(
        "post", f"/{known.pk}/lines/remove", {"line_id": str(camera.id), "line_version": 1}
    )

    for refusal in (saving, removing):
        assert (refusal.status_code, refusal.json()["current_line"]) == (409, None)
    assert named(known) == [("Kabel", 1)]


def test_whole_offer_saved_from_an_older_screen_does_not_cover_a_line() -> None:
    known, camera, cable = two_lines()
    save_line(as_(seller()), offer_id=known.pk, line_version=1, line=again(camera, name="Inna"))

    with pytest.raises(errors.OfferChangedError):
        edit_offer(
            as_(boss()), offer_id=known.pk, version=2, content=saying(again(camera), again(cable))
        )


def test_saving_the_whole_offer_counts_only_the_lines_that_changed() -> None:
    known, camera, cable = two_lines(COSTS)

    write(
        boss(),
        known,
        saying(again(cable), again(camera, costs=CostsData(purchase_net=pln("60.00")))),
    )

    # Another order changes no line; the supplier and the note do.
    assert named(known) == [("Kabel", 1), ("Kamera", 2)]


def test_line_is_added_at_the_end_once_and_taken_off() -> None:
    known, camera, _cable = two_lines()
    variant = OfferVariant.objects.get(version__offer=known).pk
    once = as_(seller(), key="k1")

    added = [
        add_line(once, offer_id=known.pk, variant_id=variant, line=typed("Montaż"))
        for _ in range(2)
    ]
    remove_line(as_(boss()), offer_id=known.pk, line_id=id_of(camera), line_version=1)

    assert added[0] == added[1]
    assert named(known) == [("Kabel", 1), ("Montaż", 1)]
    # The same variant all the time, so another screen can still add to it.
    assert OfferVariant.objects.get(version__offer=known).pk == variant
    assert [*OfferLine.objects.order_by("position").values_list("position", flat=True)] == [1, 2]


def test_line_added_from_an_older_screen_is_a_conflict_and_not_a_wrong_variant() -> None:
    known, camera, _cable = two_lines()
    before = OfferVariant.objects.get(version__offer=known).pk
    # Saving the whole offer writes its variants anew.
    write(boss(), known, saying(again(camera)))

    with pytest.raises(errors.OfferChangedError):
        add_line(as_(seller()), offer_id=known.pk, variant_id=before, line=typed("Montaż"))


def test_line_goes_only_to_a_variant_of_this_offer() -> None:
    known, other = offer(), offer()
    foreign = OfferVariant.objects.get(version__offer=other).pk

    with pytest.raises(errors.OfferVariantMissingError):
        add_line(as_(boss()), offer_id=known.pk, variant_id=foreign, line=typed())


def test_line_of_another_kind_or_with_an_identifier_is_refused() -> None:
    known, camera, _cable = two_lines()
    variant = OfferVariant.objects.get(version__offer=known).pk

    with pytest.raises(errors.OfferLineUnknownError):
        save_line(
            as_(boss()),
            offer_id=known.pk,
            line_version=1,
            line=again(camera, kind=LineKind.TEXT),
        )
    with pytest.raises(errors.OfferLineUnknownError):
        add_line(as_(boss()), offer_id=known.pk, variant_id=variant, line=typed(id=camera.id))


def test_variant_has_an_end() -> None:
    known = offer()
    write(boss(), known, saying(*[typed(f"Pozycja {one}") for one in range(MOST_LINES)]))
    variant = OfferVariant.objects.get(version__offer=known).pk

    with pytest.raises(errors.OfferTooManyLinesError):
        add_line(as_(boss()), offer_id=known.pk, variant_id=variant, line=typed())


def test_one_line_is_guarded_like_the_whole_offer() -> None:
    """While the owner reads, after the approval, and once the customer has it."""
    anna, asked, agreed, out = seller(), waiting(), approved(), sent()

    def change(known: Offer) -> None:
        line_id, version = line_seen(known)
        line = typed(price="90.00", id=line_id)
        save_line(as_(anna), offer_id=known.pk, line_version=version, line=line)

    with pytest.raises(errors.OfferWaitingError):
        change(asked)
    with pytest.raises(errors.OfferFrozenError):
        change(out)
    change(agreed)

    assert card(boss(), agreed).row.state is OfferState.DRAFT
    event = Event.objects.filter(type="offer.version.changed").order_by("id").last()
    assert event is not None
    assert event.payload["data"]["undone"] == ["PRICES"]
    with pytest.raises(errors.OfferNotApprovedError):
        mark_sent(as_(anna), offer_id=agreed.pk, version=5)


def test_costs_in_a_line_need_their_right_and_stay_without_it() -> None:
    known, camera, _cable = two_lines(COSTS)
    piotr_ = without_costs(piotr())
    variant = OfferVariant.objects.get(version__offer=known).pk

    with pytest.raises(AccessDeniedError):
        save_line(as_(piotr_), offer_id=known.pk, line_version=1, line=again(camera, costs=COSTS))
    with pytest.raises(AccessDeniedError):
        add_line(as_(piotr_), offer_id=known.pk, variant_id=variant, line=typed(costs=COSTS))
    save_line(
        as_(piotr_), offer_id=known.pk, line_version=1, line=again(camera, unit_price=pln("95.00"))
    )

    kept = lines_of(card(boss(), known))[0].costs
    assert kept is not None
    assert (kept.purchase_net, kept.note) == (Decimal("60.00"), "Zapytać")


def test_team_talks_about_an_offer_and_about_a_line() -> None:
    anna, (known, camera, _cable) = seller(), two_lines()
    panel = Panel(anna)
    address = f"/{known.pk}/comments"

    added = panel.ask("post", address, {"text": "Dolicz dojazd"}, key="k1")
    add_comment(as_(boss()), offer_id=known.pk, text="Jaka wysokość?", line_id=camera.id)

    assert added.status_code == 201
    read = panel.read(address).json()
    assert {(one["text"], one["line_id"]) for one in read["rows"]} == {
        ("Dolicz dojazd", None),
        ("Jaka wysokość?", str(camera.id)),
    }
    # What somebody has written stays out of the log and of the offer itself.
    assert "Dolicz" not in str([one.payload for one in Event.objects.all()])
    assert "Dolicz" not in panel.read(f"/{known.pk}").content.decode()


def test_older_comments_come_in_parts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("apps.offers.application.queries.PAGE", 2)
    known = offer()
    for number in range(3):
        add_comment(as_(boss()), offer_id=known.pk, text=f"Wpis {number}")

    first = offer_comments(boss(), known.pk)
    rest = offer_comments(boss(), known.pk, before=first.rows[-1].id)

    assert (len(first.rows), first.has_more, len(rest.rows), rest.has_more) == (2, True, 1, False)
    assert {one.text for one in (*first.rows, *rest.rows)} == {"Wpis 0", "Wpis 1", "Wpis 2"}


def test_comment_says_something_and_about_this_offer() -> None:
    known, (_other, camera, _cable) = offer(), two_lines()

    with pytest.raises(errors.OfferCommentEmptyError):
        add_comment(as_(boss()), offer_id=known.pk, text="   ")
    with pytest.raises(errors.OfferLineUnknownError):
        add_comment(as_(boss()), offer_id=known.pk, text="Pilne", line_id=camera.id)
