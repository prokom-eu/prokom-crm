"""What the customer reads holds nothing of ours (KA 1 of step 1.16, docs/07 §5)."""

from dataclasses import asdict, fields, is_dataclass, replace
from pathlib import Path
from typing import Any, get_args

import pytest

from apps.offers.application import page, printout
from apps.offers.application.commands import mark_sent
from apps.offers.application.dto import CostsData
from apps.offers.application.page import page_for_customer
from apps.offers.application.printout import printed
from apps.offers.domain.content import Block
from apps.offers.models import Offer, OfferLine
from apps.offers.tests.builders import offer_in, saying, typed, write
from core.dataclass.classes import DataClass
from core.dataclass.fields import class_of
from core.domain.lines import BusinessLine
from tests.company import ANNA, as_, boss, customer
from tests.goods import pln
from tests.work import give_customer, led_by

pytestmark = pytest.mark.django_db
# The profit of one piece sold for 150.00 and bought for 123.45, as margin and as markup.
SECRETS = ("123.45", "123,45", "26.55", "26,55", "17.70", "17,70", "21.51", "21,51")
TALK, SHORT = "Dzwonić po południu", "Skrót tajny"
WORDS = ("Hurtownia Tajna", "Nie mówić o rabacie", TALK, SHORT, ANNA.last_name, ANNA.email)
# The whole list of what leaves the company. A new name needs a decision of Krystian (docs/15).
ALLOWED = {
    "CustomerPage": """number version brand layout basis valid_until intro terms cheaper_way buyer
        issuer_name has_summary has_how_to_order variants company""",
    "PageVariant": "name lines net vat gross by_rate",
    "PageLine": """name description parameters unit vat_rate quantity unit_price discount_percent
        value""",
    "RateShown": "vat_rate net vat gross",
    "Buyer": "name nip address",
    "Company": "name details phone email",
}


def for_known_customer() -> Offer:
    """With everything that the customer must not read."""
    buyer = customer(
        "Pensjonat Świerk (przykład)",
        BusinessLine.BUSINESS,
        person=ANNA,
        how_to_talk=TALK,
        short_name=SHORT,
    )
    case = led_by(boss(), BusinessLine.BUSINESS)
    give_customer(case.pk, buyer.pk)
    known = offer_in(case.pk)
    costs = CostsData(purchase_net=pln("123.45"), supplier=WORDS[0], note=WORDS[1])
    content = saying(typed(price="150.00", costs=costs), blocks=frozenset(Block))
    write(boss(), known, content)
    return known


def shapes_in(shape: Any) -> dict[str, set[str]]:
    """The page and everything inside it, with the names of their fields."""
    found = {shape.__name__: {one.name for one in fields(shape)}}
    for one in fields(shape):
        for inner in (one.type, *get_args(one.type)):
            if is_dataclass(inner):
                found |= shapes_in(inner)
    return found


def test_page_holds_only_what_somebody_has_agreed_to_show() -> None:
    allowed = {shape: set(names.split()) for shape, names in ALLOWED.items()}

    assert shapes_in(page.CustomerPage) == allowed


@pytest.mark.parametrize("is_sent", [True, False])
def test_neither_the_page_nor_the_printout_says_what_is_ours(is_sent: bool) -> None:
    known = for_known_customer()
    if is_sent:
        mark_sent(as_(boss()), offer_id=known.pk, version=2)
    shown = page_for_customer(known.versions.get())

    for text in (str(asdict(shown)), printed(shown, is_draft=not is_sent)):
        assert "150" in text
        assert "Pensjonat Świerk" in text
        assert not [secret for secret in (*SECRETS, *WORDS) if secret in text]


def test_what_people_write_never_becomes_a_part_of_the_page() -> None:
    attack = "<script>alert(1)</script><img src=http://attacker.example/x>"
    shown = attacked(page_for_customer(for_known_customer().versions.get()), attack)

    text = printed(shown, is_draft=False)

    assert text.count("&lt;script&gt;") > 15
    assert "<script" not in text
    assert "<img" not in text


def attacked(value: Any, attack: str) -> Any:
    """Every text of the page, however deep it is, replaced by the attack."""
    if type(value) is str:
        return attack
    if type(value) is tuple:
        return tuple(attacked(one, attack) for one in value) or ((attack, attack),)
    if is_dataclass(value) and not isinstance(value, type):
        return replace(
            value, **{one.name: attacked(getattr(value, one.name), attack) for one in fields(value)}
        )
    return value


def test_template_never_turns_the_escaping_off() -> None:
    folder = Path(printout.__file__).parents[1] / "templates"
    texts = [one.read_text(encoding="utf-8") for one in folder.rglob("*.html")]

    assert texts
    for text in texts:
        assert "safe" not in text
        assert "autoescape" not in text
        styles = text.split("<style>")[1].split("</style>")[0]
        assert styles.count("{{") == styles.count("{{ colors.")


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
