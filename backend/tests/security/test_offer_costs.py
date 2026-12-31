"""What we pay and earn stays with those who may see it (docs/07 §2, KA 5 of step 1.14)."""

import logging
from decimal import Decimal
from typing import Any

import pytest
import time_machine

from apps.offers.application.commands import approve_offer, ask_approval, edit_offer, set_deputy
from apps.offers.application.dto import (
    CostsData,
    OfferCard,
    OfferFilters,
    VersionData,
    VersionShown,
)
from apps.offers.application.queries import offer_list, offer_row, preview
from apps.offers.domain.pricing import Basis, Line, LineWarning, Purchase, profit_of
from apps.offers.domain.states import OfferState
from apps.offers.models import Offer, OfferLine, OfferVariant
from apps.offers.tests.api import Panel, content, line
from apps.offers.tests.builders import (
    again,
    card,
    copied,
    lines_of,
    offer,
    saying,
    sent,
    typed,
    without_costs,
    write,
)
from core.auth.models import StaffUser
from core.auth.tests.builders import NOW
from core.domain.money import VAT_RATES
from core.events.models import Event
from core.permissions.application.access import AccessDeniedError
from tests.company import as_, boss, seller
from tests.goods import TODAY, pln, priced
from tests.work import led_by

pytestmark = pytest.mark.django_db
PAID, SUPPLIER, NOTE = "123.45", "Hurtownia Tajna", "Nie mówić o rabacie"
# The profit of one piece sold for 150.00, and what it is a share of.
SECRETS = (PAID, SUPPLIER, NOTE, "26.55", "17.70", "21.51")
COSTS = CostsData(purchase_net=pln(PAID), supplier=SUPPLIER, note=NOTE)


def anna() -> StaffUser:
    return without_costs(seller())


def sold() -> tuple[Offer, OfferCard]:
    """An offer with a cost, prepared by somebody who may see it."""
    known = offer()
    return known, write(boss(), known, saying(typed(price="150.00", costs=COSTS)))


def hides(content: VersionShown) -> bool:
    return all(
        variant.profit is None and all(line.costs is None for line in variant.lines)
        for variant in content.variants
    )


def test_person_with_the_right_sees_what_the_others_do_not() -> None:
    known, full = sold()
    person = anna()

    seen = card(person, known)

    assert not hides(full.content)
    assert full.row.profit is not None
    assert hides(seen.content)
    assert offer_row(person, known.pk).profit is None
    assert offer_list(person, OfferFilters()).rows[0].profit is None
    assert seen.content.variants[0].net == Decimal("150.00")


def test_preview_and_saving_without_the_right_show_no_cost_and_no_warning() -> None:
    known, person = offer(), anna()
    below = saying(copied(priced(PAID, supplier=SUPPLIER).pk, price="1.00"))

    assert hides(preview(person, known.pk, below, day=TODAY))
    assert hides(write(person, known, below).content)


def test_cost_is_known_to_the_owner_also_when_somebody_without_the_right_added_the_line() -> None:
    known = offer()
    write(anna(), known, saying(copied(priced(PAID, supplier=SUPPLIER).pk)))

    line = lines_of(card(boss(), known))[0]

    assert line.costs is not None
    assert (line.costs.purchase_net, line.costs.supplier) == (Decimal(PAID), "")


def test_saving_without_the_right_leaves_the_costs_as_they_were() -> None:
    known, full = sold()
    person = anna()
    changed = again(lines_of(card(person, known))[0], quantity=Decimal(2))

    write(person, known, saying(changed))

    before, after = lines_of(full)[0].costs, lines_of(card(boss(), known))[0].costs
    assert after == before


@pytest.mark.parametrize("costs", [COSTS, CostsData()])
def test_person_without_the_right_writes_no_cost(costs: CostsData) -> None:
    known, person = offer(), anna()
    content = saying(typed(costs=costs))

    with pytest.raises(AccessDeniedError) as saved:
        edit_offer(as_(person), offer_id=known.pk, version=1, content=content)
    with pytest.raises(AccessDeniedError):
        preview(person, known.pk, content, day=TODAY)

    assert PAID not in repr(saved.value)
    assert not OfferLine.objects.exists()


def _many(cost: str) -> VersionData:
    # 999999 pieces for 1 zł fit in the database, and their cost may not.
    return saying(copied(priced(cost).pk, price="1.00", quantity=Decimal(999_999)))


@pytest.mark.parametrize("cost", ["1.00", "99999.00"])
def test_size_of_a_cost_cannot_be_guessed_from_an_error(cost: str) -> None:
    """The same answer for a small and for a huge one, however many pieces somebody tries."""
    known, person = offer(), anna()

    seen = write(person, known, _many(cost))

    assert seen.content.variants[0].net == Decimal("999999.00")
    assert hides(seen.content)


def test_profit_that_does_not_fit_is_unknown() -> None:
    profit = write(boss(), offer(), _many("99999.00")).content.variants[0].profit

    assert profit is not None
    assert (profit.profit, profit.cost_net, profit.unknown_lines) == (None, None, 1)


def test_counted_profit_and_cost_do_not_show_when_they_get_into_a_log() -> None:
    line = Line(
        unit_price=pln("150.00"),
        entered_as=Basis.NET,
        vat_rate=VAT_RATES[0],
        purchase=Purchase(pln(PAID), TODAY),
    )

    shown = repr((line.purchase, profit_of([line], Basis.NET)))

    assert not any(secret in shown for secret in SECRETS)


def test_costs_stay_out_of_the_event_log_and_the_logs(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG):
        known, full = sold()
    kept = [event.payload for event in Event.objects.filter(type__startswith="offer.")]
    objects = (
        COSTS,
        typed(costs=COSTS),
        saying(typed(costs=COSTS)),
        full,
        offer_list(boss(), OfferFilters()),
        [*OfferLine.objects.all(), *OfferVariant.objects.all(), known],
    )
    # why: the SQL of the test database holds everything; it is not logged in production.
    logged = [one.getMessage() for one in caplog.records if one.name != "django.db.backends"]

    for secret in SECRETS:
        assert secret not in repr(kept)
        assert secret not in repr(objects)
        assert secret not in "".join(logged)


def _answers(person: StaffUser, known: Offer) -> list[Any]:
    """Everything that the API may say about this offer, also when it refuses."""
    version = Offer.objects.get(pk=known.pk).version
    kept = str(OfferLine.objects.get(variant__version__offer=known).pk)
    from_catalog = str(priced(PAID, supplier=SUPPLIER).pk)
    written = content(
        person.pk,
        line(id=kept, unit_price="150.00"),
        line(name="", catalog_id=from_catalog, unit_price="1.00"),
    )
    wrong = content(person.pk, line(id=kept, quantity="0.000"))
    address = f"/{known.pk}"
    with time_machine.travel(NOW, tick=False):
        panel = Panel(person)
        return [
            panel.read(address),
            panel.read(f"{address}/versions/1"),
            panel.ask("post", "/search", {}),
            panel.ask("post", f"{address}/preview", written),
            panel.ask("post", f"{address}/preview", wrong),
            panel.ask("put", address, {"version": version, "content": wrong}),
            panel.ask("put", address, {"version": version, "content": written}),
            panel.ask("put", address, {"version": version, "content": written}),
        ]


STATUSES = [200, 200, 200, 200, 400, 400, 200, 409]


def test_no_answer_of_the_api_names_or_holds_a_cost() -> None:
    known, _full = sold()

    answers = _answers(anna(), known)

    assert [one.status_code for one in answers] == STATUSES
    assert "current" in answers[-1].json()
    seen = "".join(one.content.decode() for one in answers)
    for secret in (*SECRETS, "cost", "purchase", "supplier", "profit", "margin", "markup"):
        assert secret not in seen
    assert "warnings" not in seen


def test_answers_for_a_person_with_the_right_hold_all_of_them() -> None:
    known, _full = sold()

    answers = _answers(seller(), known)

    assert [one.status_code for one in answers] == STATUSES
    before = answers[0].content.decode()
    assert all(secret in before for secret in SECRETS)
    # The preview, what was saved, and what the second person gets.
    for place in (3, 6, 7):
        seen = answers[place].content.decode()
        assert all(secret in seen for secret in (PAID, SUPPLIER, NOTE, "BELOW_PURCHASE"))


def test_cost_sent_without_the_right_is_refused() -> None:
    known, person = offer(), anna()
    costs = {"purchase_net": PAID, "supplier": SUPPLIER, "valid_to": None, "note": NOTE}
    written = content(person.pk, line(costs=costs))

    with time_machine.travel(NOW, tick=False):
        panel = Panel(person)
        answers = [
            panel.ask("post", f"/{known.pk}/preview", written),
            panel.ask("put", f"/{known.pk}", {"version": 1, "content": written}),
        ]

    for answer in answers:
        assert (answer.status_code, answer.json()["code"]) == (403, "access_denied")
        assert PAID not in answer.content.decode()


def test_life_of_an_offer_shows_no_cost_either() -> None:
    known = sent(line=typed(price="150.00", costs=COSTS))
    case = led_by(boss())
    address = f"/{known.pk}"

    with time_machine.travel(NOW, tick=False):
        panel = Panel(anna())
        answers = [
            panel.ask("post", f"{address}/reject", {"version": 3}),
            panel.ask("post", f"{address}/versions", {"version": 4}),
            # Nobody has approved it yet.
            panel.ask("post", f"{address}/sent", {"version": 5}),
            panel.ask("post", f"{address}/copy", {"case_id": str(case.pk)}),
        ]
        answers.append(panel.read(f"/{answers[-1].json()['id']}"))

    assert [one.status_code for one in answers] == [200, 200, 409, 201, 200]
    seen = "".join(one.content.decode() for one in answers)
    for secret in (*SECRETS, "cost", "purchase", "supplier", "profit", "warnings"):
        assert secret not in seen


def test_warnings_without_amounts_come_only_when_the_owner_has_the_offer() -> None:
    """KA 10 of step 1.15. With a price that can still be changed they would tell the cost (S64)."""
    known, person = offer(), anna()
    below = typed(price="100.00", costs=COSTS)
    write(boss(), known, saying(below))

    def warned() -> list[object]:
        return [line.warnings for line in lines_of(card(person, known))]

    assert warned() == [None]
    ask_approval(as_(person), offer_id=known.pk, version=2)
    waiting = card(person, known)
    assert (warned(), hides(waiting.content)) == ([(LineWarning.BELOW_PURCHASE,)], True)
    approve_offer(as_(boss()), offer_id=known.pk, version=3)
    assert warned() == [(LineWarning.BELOW_PURCHASE,)]
    # An approved offer may be changed, so counting it anew says nothing.
    kept = saying(again(lines_of(waiting)[0]))
    assert [
        line.warnings for line in preview(person, known.pk, kept, day=TODAY).variants[0].lines
    ] == [None]

    written = write(person, known, saying(again(lines_of(waiting)[0], unit_price=pln("123.44"))))

    assert written.row.state == OfferState.DRAFT
    assert warned() == [None]


def test_answer_with_the_owner_names_the_warning_and_no_cost() -> None:
    known = offer()
    write(boss(), known, saying(typed(price="100.00", costs=COSTS)))
    ask_approval(as_(boss()), offer_id=known.pk, version=2)

    with time_machine.travel(NOW, tick=False):
        shown = Panel(anna()).read(f"/{known.pk}")

    assert shown.json()["content"]["variants"][0]["lines"][0]["warnings"] == ["BELOW_PURCHASE"]
    for secret in (*SECRETS, "cost", "supplier", "profit", "margin"):
        assert secret not in shown.content.decode()


def test_deputy_without_costs_who_may_write_gets_no_warning_to_try_prices_against() -> None:
    """A deputy corrects an offer that waits, so a warning would tell the cost try by try (S64)."""
    known, person = offer(), anna()
    write(boss(), known, saying(typed(price="100.00", costs=COSTS)))
    ask_approval(as_(boss()), offer_id=known.pk, version=2)
    assert lines_of(card(person, known))[0].warnings == (LineWarning.BELOW_PURCHASE,)

    set_deputy(as_(boss()), person_id=person.pk, last_day=TODAY)
    line = again(lines_of(card(person, known))[0], unit_price=pln("99.00"))
    tried = write(person, known, saying(line))

    assert tried.row.state == OfferState.WAITING
    assert (lines_of(tried)[0].warnings, hides(tried.content)) == (None, True)
