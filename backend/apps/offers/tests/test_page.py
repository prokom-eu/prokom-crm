"""The offer as the customer reads it (docs/07 §4 and §5)."""

from datetime import date
from decimal import Decimal

import pytest

from apps.offers.application.commands import mark_sent
from apps.offers.application.dto import VariantData
from apps.offers.application.page import Brand, CustomerPage, page_for_customer, page_for_staff
from apps.offers.application.printout import printed
from apps.offers.domain.content import Block, Layout, LineKind
from apps.offers.domain.pricing import Basis
from apps.offers.models import Offer
from apps.offers.tests.builders import offer, offer_in, saying, typed, write
from core.auth.models import StaffUser
from core.domain.lines import BusinessLine
from core.modules.tests.builders import turn
from tests.company import MARIA, NIP, as_, boss, customer, merged, rename_customers
from tests.goods import TODAY
from tests.work import give_customer, led_by

pytestmark = pytest.mark.django_db
ADDRESS = "Zmyślona 5, 34-700 Rabka-Zdrój"
NAME = "Pensjonat Świerk (przykład)"


def page(known: Offer) -> CustomerPage:
    return page_for_customer(known.versions.order_by("-number")[0])


def for_company() -> Offer:
    buyer = customer(NAME, BusinessLine.BUSINESS, nip=NIP, person=MARIA)
    buyer.addresses.create(
        kind="HEADQUARTERS", street="Zmyślona 5", postal_code="34-700", city="Rabka-Zdrój"
    )
    case = led_by(boss(), BusinessLine.BUSINESS)
    give_customer(case.pk, buyer.pk)
    return offer_in(case.pk)


def test_page_says_what_is_sold_for_how_much_and_until_when() -> None:
    known = offer()
    product = typed(price="100.00", quantity=Decimal(3), discount_percent=Decimal(10))
    write(boss(), known, saying(product, intro="Dzień dobry", terms="Montaż w 7 dni"))

    shown = page(known)
    (variant,) = shown.variants
    (line,) = variant.lines

    assert (shown.number, shown.version, shown.valid_until) == (known.number, 1, TODAY)
    assert (shown.intro, shown.terms) == ("Dzień dobry", "Montaż w 7 dni")
    assert (line.quantity, line.discount_percent) == (Decimal(3), Decimal(10))
    assert (line.unit_price, line.value) == (Decimal("90.00"), Decimal("270.00"))
    assert (variant.net, variant.vat, variant.gross) == (
        Decimal("270.00"),
        Decimal("62.10"),
        Decimal("332.10"),
    )


def test_prices_of_an_offer_for_a_private_person_are_gross() -> None:
    known = offer()
    write(boss(), known, saying(typed(price="123.00", entered_as=Basis.GROSS), basis=Basis.GROSS))

    line = page(known).variants[0].lines[0]

    assert (line.unit_price, line.value) == (Decimal("123.00"), Decimal("123.00"))


def test_text_has_no_amounts() -> None:
    known = offer()
    words = typed("Uwaga ćwiczebna", kind=LineKind.TEXT, unit="", vat_rate="", unit_price=None)
    write(boss(), known, saying(typed(), words))

    line = page(known).variants[0].lines[1]

    assert (line.quantity, line.unit_price, line.value) == (None, None, None)


def test_block_that_is_turned_off_is_not_on_the_page() -> None:
    known = for_company()
    words = {"intro": "Wstęp", "terms": "Warunki", "cheaper_way": "Naprawa"}
    write(boss(), known, saying(typed(), blocks=frozenset(), **words))

    shown = page(known)

    assert (shown.intro, shown.terms, shown.cheaper_way) == ("", "", "")
    assert (shown.buyer, shown.issuer_name) == (None, "")
    assert not shown.has_summary
    assert not shown.has_how_to_order


def test_page_names_the_customer_and_the_person_to_call() -> None:
    known = for_company()
    write(boss(), known, saying(typed(), blocks=frozenset(Block)))

    shown = page(known)

    assert shown.buyer is not None
    assert (shown.buyer.name, shown.buyer.nip) == (NAME, NIP)
    assert shown.buyer.address == ADDRESS
    assert shown.issuer_name == boss().full_name


def test_sent_page_stays_when_the_customer_and_the_person_change_their_names() -> None:
    """docs/16, S109."""
    known = for_company()
    write(boss(), known, saying(typed(), blocks=frozenset(Block)))
    mark_sent(as_(boss()), offer_id=known.pk, version=2)
    before = page(known)

    StaffUser.objects.update(full_name="Ktoś Inny")
    rename_customers("Nowa nazwa (przykład)")

    assert page(known) == before
    assert before.buyer is not None
    assert (before.buyer.name, before.buyer.address) == (NAME, ADDRESS)


def test_offer_without_a_customer_names_nobody_before_and_after_sending() -> None:
    known = offer()
    write(boss(), known, saying(typed(), blocks=frozenset(Block)))
    assert page(known).buyer is None

    mark_sent(as_(boss()), offer_id=known.pk, version=2)

    assert page(known).buyer is None


def test_merged_card_gives_the_data_of_the_one_that_stayed() -> None:
    case = led_by(boss(), BusinessLine.BUSINESS)
    pair = merged()
    give_customer(case.pk, pair.source_id)
    known = offer_in(case.pk)

    shown = page(known)

    assert shown.buyer is not None
    assert shown.buyer.name == pair.target.name


@pytest.mark.parametrize("is_sent", [True, False])
def test_person_who_does_not_see_the_customer_does_not_read_them_here(is_sent: bool) -> None:
    known = for_company()
    write(boss(), known, saying(typed(), blocks=frozenset(Block)))
    if is_sent:
        mark_sent(as_(boss()), offer_id=known.pk, version=2)
    version = known.versions.get()
    assert page_for_staff(boss(), version) == page_for_customer(version)

    turn("customers", on=False)

    assert page_for_staff(boss(), version).buyer is None
    assert page_for_customer(version).buyer is not None


@pytest.mark.parametrize(
    ("line", "brand"),
    [
        (BusinessLine.BUSINESS, Brand.BUSINESS),
        (BusinessLine.INSTALLATIONS, Brand.TEAM),
        (BusinessLine.SOFTWARE, Brand.TEAM),
        (BusinessLine.SHOPS, Brand.CLIENT),
    ],
)
def test_line_of_the_company_chooses_the_colors(line: BusinessLine, brand: Brand) -> None:
    assert page(offer(line=line)).brand == brand


def test_printout_reads_like_polish() -> None:
    known = for_company()
    product = typed(price="1234.50", quantity=Decimal("2.500"), unit="m")
    write(boss(), known, saying(product, valid_until=date(2027, 1, 20)))

    text = printed(page(known), is_draft=False).replace("\N{NO-BREAK SPACE}", " ")

    for expected in (known.number, "20 stycznia 2027", "1 234,50 zł", "2,5 m", "3 086,25 zł", NAME):
        assert expected in text


def test_only_a_draft_says_that_it_is_one() -> None:
    known = offer()
    write(boss(), known, saying(typed()))

    assert "Projekt" in printed(page(known), is_draft=True)
    assert "Projekt" not in printed(page(known), is_draft=False)


def test_comparison_shows_every_variant_with_its_sum_and_no_common_one() -> None:
    known = offer()
    variants = tuple(
        VariantData(name=name, lines=(typed(price=price),))
        for name, price in (("Podstawa", "100.00"), ("Komfort", "200.00"))
    )
    write(boss(), known, saying(layout=Layout.COMPARISON, variants=variants))

    text = printed(page(known), is_draft=False)

    assert [one.name for one in page(known).variants] == ["Podstawa", "Komfort"]
    assert "123,00" in text
    assert "246,00" in text
    assert "369,00" not in text


@pytest.mark.parametrize("layout", Layout)
def test_printout_without_the_summary_has_no_sums(layout: Layout) -> None:
    known = offer()
    blocks = frozenset(Block) - {Block.SUMMARY}
    write(boss(), known, saying(typed(price="100.00"), layout=layout, blocks=blocks))

    assert "123,00" not in printed(page(known), is_draft=False)
