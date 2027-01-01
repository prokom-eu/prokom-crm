"""What the customer reads holds nothing of ours (KA 1 of step 1.16, docs/07 §5)."""

from dataclasses import asdict, fields, is_dataclass
from typing import Any, get_args

import pytest

from apps.offers.application import page
from apps.offers.application.dto import CostsData
from apps.offers.application.page import page_of
from apps.offers.application.printout import printed
from apps.offers.models import Offer, OfferLine, OfferVersion
from apps.offers.tests.builders import offer, saying, typed, write
from core.dataclass.classes import DataClass
from core.dataclass.fields import class_of
from tests.company import boss
from tests.goods import pln

pytestmark = pytest.mark.django_db
# The profit of one piece sold for 150.00 and bought for 123.45, as margin and as markup.
SECRETS = ("123.45", "123,45", "26.55", "26,55", "17.70", "17,70", "21.51", "21,51")
WORDS = ("Hurtownia Tajna", "Nie mówić o rabacie")
FORBIDDEN = {
    "cost",
    "purchase",
    "profit",
    "margin",
    "markup",
    "supplier",
    "note",
    "warning",
    "unknown",
    "catalog",
    "id",
    "rejected",
    "how_to_talk",
}


def with_everything() -> Offer:
    known = offer()
    costs = CostsData(purchase_net=pln("123.45"), supplier=WORDS[0], note=WORDS[1])
    write(boss(), known, saying(typed(price="150.00", costs=costs)))
    return known


def newest(known: Offer) -> OfferVersion:
    return known.versions.order_by("-number")[0]


def names_in(shape: Any) -> set[str]:
    """Every field of the page, also of what is inside it."""
    found: set[str] = set()
    for one in fields(shape):
        found.add(one.name)
        for inner in (one.type, *get_args(one.type)):
            if is_dataclass(inner):
                found |= names_in(inner)
    return found


def test_page_has_no_field_for_what_is_ours() -> None:
    parts = {part for name in names_in(page.CustomerPage) for part in name.split("_")}

    assert "lines" in names_in(page.CustomerPage)
    assert not parts & FORBIDDEN


@pytest.mark.parametrize("is_draft", [True, False])
def test_neither_the_page_nor_the_printout_says_what_we_pay_and_earn(is_draft: bool) -> None:
    shown = page_of(newest(with_everything()))

    for text in (str(asdict(shown)), printed(shown, is_draft=is_draft)):
        assert "150" in text
        assert not [secret for secret in (*SECRETS, *WORDS) if secret in text]


def test_what_people_write_never_becomes_a_part_of_the_page() -> None:
    attack = "<script>alert(1)</script><img src=http://attacker.example/x>"
    known = offer()
    write(boss(), known, saying(typed(name=attack, description=attack), intro=attack, terms=attack))

    text = printed(page_of(newest(known)), is_draft=False)

    assert text.count("&lt;script&gt;") == 4
    assert "<script" not in text
    assert "<img" not in text


def test_page_takes_only_what_is_allowed_out_of_the_line() -> None:
    """A new confidential field of a line gets on the page only when somebody puts it here."""
    shown = {one.name for one in fields(page.PageLine)}
    confidential = {
        field.name
        for field in OfferLine._meta.concrete_fields
        if class_of(field) is DataClass.CONFIDENTIAL
    }

    assert confidential
    assert not shown & confidential
