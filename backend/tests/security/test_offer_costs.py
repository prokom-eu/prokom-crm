"""What we pay and earn stays with those who may see it (docs/07 §2, KA 5 of step 1.14)."""

import logging
from decimal import Decimal

import pytest

from apps.offers.application.commands import edit_offer
from apps.offers.application.dto import (
    CostsData,
    OfferCard,
    OfferFilters,
    VersionData,
    VersionShown,
)
from apps.offers.application.queries import offer_list, offer_row, preview
from apps.offers.domain.pricing import Basis, Line, Purchase, profit_of
from apps.offers.models import Offer, OfferLine, OfferVariant
from apps.offers.tests.builders import (
    again,
    card,
    copied,
    lines_of,
    offer,
    saying,
    typed,
    without_costs,
    write,
)
from core.auth.models import StaffUser
from core.domain.money import VAT_RATES
from core.events.models import Event
from core.permissions.application.access import AccessDeniedError
from tests.company import as_, boss, seller
from tests.goods import TODAY, pln, priced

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
