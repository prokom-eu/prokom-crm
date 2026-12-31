"""What people write in an offer, what is copied and what is counted (step 1.14)."""

from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.offers.application import errors
from apps.offers.application.commands import edit_offer
from apps.offers.application.dto import CostsData, CostsShown, VariantData, VersionData
from apps.offers.application.queries import preview
from apps.offers.domain.content import Block, Layout, LineKind, OfferVariantsError
from apps.offers.domain.pricing import Basis, InvalidDiscountError, LineWarning
from apps.offers.domain.states import OfferState
from apps.offers.models import Offer, OfferLine
from apps.offers.tests.builders import (
    again,
    card,
    copied,
    lines_of,
    offer,
    offer_in,
    saying,
    typed,
    write,
)
from core.domain.ids import new_id
from core.domain.lines import BusinessLine
from core.domain.money import Money
from core.events.models import Event
from tests.company import as_, boss, customer, merged, seller
from tests.goods import TODAY, Parameter, change, new_price, pln, priced, product, service
from tests.work import closed, give_customer, led_by

pytestmark = pytest.mark.django_db
ZL = Decimal


def costs(shown: Any, place: int = 0) -> CostsShown:
    found = lines_of(shown)[place].costs
    assert found is not None
    return found


@pytest.mark.parametrize(
    ("basis", "net", "vat", "gross"),
    [(Basis.NET, "243.87", "56.09", "299.96"), (Basis.GROSS, "243.88", "56.09", "299.97")],
)
def test_server_counts_the_sums_in_the_basis_of_the_offer(
    basis: Basis, net: str, vat: str, gross: str
) -> None:
    three = typed(price="99.99", entered_as=Basis.GROSS, quantity=Decimal(3))

    shown = write(boss(), offer(), saying(three, basis=basis))

    variant = shown.content.variants[0]
    assert (variant.net, variant.vat, variant.gross) == (ZL(net), ZL(vat), ZL(gross))
    assert (shown.row.net, shown.row.gross) == (ZL(net), ZL(gross))
    assert [(one.vat_rate, one.gross) for one in variant.by_rate] == [("23", ZL(gross))]


def test_saving_leaves_a_trace_without_what_was_written() -> None:
    anna = seller()
    known = offer(anna)

    shown = write(anna, known, saying(typed(), intro="Dla Pani Anny"))

    assert (shown.row.version, shown.content.intro) == (2, "Dla Pani Anny")
    event = Event.objects.get(type="offer.version.changed")
    assert (event.actor_id, event.case_id) == (anna.pk, known.case_id)
    assert event.payload == {"data": {"version": 1}}


def test_product_from_the_catalog_is_copied_with_its_cost() -> None:
    thing = priced("100.00", supplier="Hurtownia (przykład)")

    shown = write(boss(), offer(), saying(copied(thing.pk)))

    line = lines_of(shown)[0]
    assert (line.name, line.unit, line.vat_rate) == (thing.name, "szt.", "23")
    assert (line.catalog_id, line.value) == (thing.pk, ZL("150.00"))
    # Nobody asked for the supplier, and its name is a secret of its own.
    assert (costs(shown).purchase_net, costs(shown).supplier) == (ZL("100.00"), "")
    assert (costs(shown).since, costs(shown).source) == (TODAY, "MANUAL")
    profit = shown.content.variants[0].profit
    assert profit is not None
    assert (profit.profit, profit.margin_percent, profit.markup_percent) == (
        ZL("50.00"),
        ZL("33.33"),
        ZL("50.00"),
    )


def test_change_in_the_catalog_does_not_change_a_line() -> None:
    thing = product(parameters=(Parameter("Matryca", "4 Mpx"),))
    new_price(thing, "100.00")
    known = offer()
    before = write(boss(), known, saying(copied(thing.pk)))

    change(thing, name="Inna kamera", vat_rate="8", unit="kpl.")
    new_price(thing, "250.00")

    assert card(boss(), known) == before
    assert before.content.variants[0].lines[0].parameters == (("Matryca", "4 Mpx"),)
    saved_again = write(boss(), known, saying(again(lines_of(before)[0], quantity=Decimal(2))))
    assert lines_of(saved_again)[0] == replace(
        lines_of(before)[0], version=2, quantity=Decimal(2), value=ZL("300.00")
    )


def test_what_the_person_wrote_wins_with_the_catalog() -> None:
    thing = product()

    shown = write(boss(), offer(), saying(copied(thing.pk, name="Kamera na bramę", vat_rate="8")))

    assert (lines_of(shown)[0].name, lines_of(shown)[0].vat_rate) == ("Kamera na bramę", "8")


def test_service_comes_with_the_price_and_the_cost_from_the_price_list() -> None:
    work = service()
    added = replace(copied(work.pk), kind=LineKind.SERVICE, unit_price=None)

    shown = write(boss(), offer(), saying(added))

    line = lines_of(shown)[0]
    assert (line.name, line.unit, line.unit_price) == ("Godzina pracy", "godzina", ZL("150.00"))
    assert (costs(shown).purchase_net, costs(shown).source) == (ZL("62.00"), "SERVICE_RATE")
    assert costs(shown).warnings == ()


def test_service_of_another_line_is_not_on_the_price_list() -> None:
    work = service(line=BusinessLine.SHOPS)

    for missing in (work.pk, new_id()):
        with pytest.raises(errors.CatalogItemMissingError):
            write(boss(), offer(), saying(replace(copied(missing), kind=LineKind.SERVICE)))


def test_cost_written_by_hand_replaces_the_copied_one() -> None:
    known = offer()
    first = write(boss(), known, saying(copied(priced("100.00").pk)))
    by_hand = CostsData(purchase_net=pln("90.00"), supplier="Inna", note="Termin 3 dni")

    shown = write(boss(), known, saying(again(lines_of(first)[0], costs=by_hand)))

    assert costs(shown) == CostsShown(
        purchase_net=ZL("90.00"),
        since=TODAY,
        valid_to=None,
        source="MANUAL",
        supplier="Inna",
        note="Termin 3 dni",
        warnings=(),
    )


def test_cost_in_another_currency_is_unknown_until_somebody_counts_it() -> None:
    thing = product()
    new_price(thing, "20.00", currency="EUR")

    shown = write(boss(), offer(), saying(copied(thing.pk)))

    assert costs(shown).purchase_net is None
    assert costs(shown).warnings == (LineWarning.NO_PURCHASE_PRICE,)


def test_old_and_too_low_prices_are_pointed_out() -> None:
    thing = product()
    new_price(thing, "100.00", valid_from=TODAY.replace(year=2026))

    shown = write(boss(), offer(), saying(copied(thing.pk, price="99.99")))

    assert costs(shown).warnings == (LineWarning.BELOW_PURCHASE, LineWarning.OLD_PURCHASE_PRICE)


def test_text_has_no_price_and_does_not_count() -> None:
    text = typed("Termin do ustalenia", kind=LineKind.TEXT)

    shown = write(boss(), offer(), saying(typed(), text))

    line = lines_of(shown)[1]
    assert (line.unit_price, line.value, line.quantity) == (None, None, None)
    assert (shown.row.net, costs(shown, 1).warnings) == (ZL("100.00"), ())


def test_every_compared_variant_has_its_own_sum_and_the_offer_has_none() -> None:
    variants = tuple(
        VariantData(name=name, lines=(typed(price=price),))
        for name, price in (("Oszczędny", "100.00"), ("Wygodny", "200.00"))
    )

    shown = write(boss(), offer(), saying(layout=Layout.COMPARISON, variants=variants))

    assert [(one.name, one.net) for one in shown.content.variants] == [
        ("Oszczędny", ZL("100.00")),
        ("Wygodny", ZL("200.00")),
    ]
    assert (shown.row.net, shown.row.gross, shown.row.profit) == (None, None, None)


def test_blocks_can_be_turned_off() -> None:
    shown = write(boss(), offer(), saying(blocks=frozenset({Block.TERMS, Block.INTRO})))

    assert shown.content.blocks == (Block.INTRO, Block.TERMS)


def test_preview_shows_what_saving_would_give_and_saves_nothing() -> None:
    known = offer()
    first = write(boss(), known, saying(typed()))
    content = saying(
        again(lines_of(first)[0], discount_percent=Decimal(10)), typed("Kabel", "9.99")
    )

    seen = preview(boss(), known.pk, content, day=TODAY)

    assert card(boss(), known) == first
    assert seen.variants[0].net == ZL("99.99")
    assert write(boss(), known, content).content.variants[0].net == seen.variants[0].net


def test_older_screen_does_not_overwrite_a_newer_one() -> None:
    known = offer()
    kept = write(boss(), known, saying(typed()))

    with pytest.raises(errors.OfferChangedError):
        edit_offer(as_(boss()), offer_id=known.pk, version=1, content=saying())

    assert card(boss(), known) == kept


def _content_that_is(name: str) -> VersionData:
    line = typed()
    return {
        "unknown line": lambda: saying(replace(line, id=new_id())),
        "unknown product": lambda: saying(copied(new_id())),
        "no name": lambda: saying(typed("  ")),
        "no price": lambda: saying(replace(line, unit_price=None)),
        "in euro": lambda: saying(replace(line, unit_price=Money(Decimal(1), "EUR"))),
        "cost in euro": lambda: saying(
            replace(line, costs=CostsData(purchase_net=Money(Decimal(1), "EUR")))
        ),
        "discount": lambda: saying(typed(discount_percent=Decimal(101))),
        "variants": lambda: saying(variants=()),
        "issuer": lambda: saying(issuer_id=seller(BusinessLine.SHOPS).pk),
        "too long valid": lambda: saying(valid_until=date(2028, 1, 15)),
        "long name": lambda: saying(typed("a" * 301)),
    }[name]()


@pytest.mark.parametrize(
    ("name", "error"),
    [
        ("unknown line", errors.OfferLineUnknownError),
        ("unknown product", errors.CatalogItemMissingError),
        ("no name", errors.OfferLineNameMissingError),
        ("no price", errors.OfferLinePriceMissingError),
        ("in euro", errors.OfferCurrencyError),
        ("cost in euro", errors.OfferCurrencyError),
        ("discount", InvalidDiscountError),
        ("variants", OfferVariantsError),
        ("issuer", errors.OfferIssuerError),
        ("too long valid", errors.OfferValidTooLongError),
        ("long name", errors.OfferTextTooLongError),
    ],
)
def test_mistake_saves_nothing(name: str, error: type[Exception]) -> None:
    known, content = offer(), _content_that_is(name)

    with pytest.raises(error):
        edit_offer(as_(boss()), offer_id=known.pk, version=1, content=content)
    with pytest.raises(error):
        preview(boss(), known.pk, content, day=TODAY)

    assert not OfferLine.objects.exists()


def test_line_of_another_offer_or_sent_twice_is_refused() -> None:
    known, other = offer(), offer()
    foreign = again(lines_of(write(boss(), other, saying(typed())))[0])
    own = again(lines_of(write(boss(), known, saying(typed())))[0])

    for content in (saying(foreign), saying(own, own)):
        with pytest.raises(errors.OfferLineUnknownError):
            write(boss(), known, content)


def test_only_a_draft_can_be_written_in() -> None:
    known = offer()
    Offer.objects.filter(pk=known.pk).update(state=OfferState.SENT)

    with pytest.raises(errors.OfferFrozenError):
        write(boss(), known, saying())
    with pytest.raises(errors.OfferFrozenError):
        preview(boss(), known.pk, saying(), day=TODAY)


def test_offer_may_be_valid_for_a_year() -> None:
    shown = write(boss(), offer(), saying(valid_until=date(2028, 1, 14)))

    assert shown.row.valid_until == date(2028, 1, 14)


def test_checked_cost_is_fresh_again_and_a_repeated_one_stays_old() -> None:
    """The screen sends the costs back with every save, so the same amount says nothing."""
    thing, known = product(), offer()
    long_ago = TODAY - timedelta(days=90)
    new_price(thing, "100.00", valid_from=long_ago)
    line = again(lines_of(write(boss(), known, saying(copied(thing.pk))))[0])
    same = CostsData(purchase_net=pln("100.00"))

    repeated = write(boss(), known, saying(replace(line, costs=same)))
    checked = write(boss(), known, saying(replace(line, costs=replace(same, is_checked=True))))

    assert (costs(repeated).since, costs(repeated).warnings) == (
        long_ago,
        (LineWarning.OLD_PURCHASE_PRICE,),
    )
    assert (costs(checked).since, costs(checked).warnings) == (TODAY, ())


def test_offer_of_a_closed_case_is_not_written_in() -> None:
    known, over = offer(), closed(boss())
    Offer.objects.filter(pk=known.pk).update(case_id=over.pk)

    with pytest.raises(errors.OfferCaseClosedError):
        write(boss(), known, saying(typed()))


def test_new_customer_of_the_case_gets_the_offer_only_when_somebody_says_so() -> None:
    hotel, school = customer("Hotel (przykład)"), customer("Szkoła (przykład)")
    case = led_by(boss(), customer_id=hotel.pk)
    known = offer_in(case.pk)
    assert not card(boss(), known).customer_changed
    give_customer(case.pk, school.pk)

    kept = write(boss(), known, saying(typed()))
    assert kept.row.customer is not None
    assert (kept.row.customer.id, kept.customer_changed) == (hotel.pk, True)

    edit_offer(
        as_(boss()),
        offer_id=known.pk,
        version=2,
        content=saying(typed()),
        takes_customer_of_case=True,
    )
    taken = card(boss(), known)
    assert taken.row.customer is not None
    assert (taken.row.customer.id, taken.customer_changed) == (school.pk, False)
    changes = Event.objects.filter(type="offer.version.changed").order_by("id")
    assert [one.customer_id for one in changes] == [hotel.pk, school.pk]


def test_merged_card_is_still_the_same_customer() -> None:
    pair = merged()
    known = offer_in(led_by(boss(), customer_id=pair.target_id).pk)

    give_customer(known.case_id, pair.source_id)

    assert not card(boss(), known).customer_changed


@pytest.mark.parametrize("saves", [True, False])
def test_ten_new_lines_ask_the_database_as_often_as_one(saves: bool) -> None:
    things = [priced("100.00") for _ in range(10)]
    works = [service(f"Usługa {place}") for place in range(10)]

    def asked(count: int) -> int:
        known = offer()
        lines = [copied(one.pk) for one in things[:count]]
        lines += [replace(copied(one.pk), kind=LineKind.SERVICE) for one in works[:count]]
        with CaptureQueriesContext(connection) as queries:
            if saves:
                edit_offer(as_(boss()), offer_id=known.pk, version=1, content=saying(*lines))
            else:
                preview(boss(), known.pk, saying(*lines), day=TODAY)
        return len(queries)

    assert asked(1) == asked(10)
