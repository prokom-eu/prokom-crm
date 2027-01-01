"""A link opens one offer, for a time, and gives nothing of ours (KA 1-3 of step 1.16)."""

from collections.abc import Iterator
from typing import Any

import pytest

from apps.offers.application import errors
from apps.offers.application.commands import make_link, mark_sent
from apps.offers.application.dto import CostsData
from apps.offers.application.links import address_of, ensure_link
from apps.offers.models import Offer, OfferLink
from apps.offers.tests.builders import (
    approved,
    copied,
    offer_in,
    saying,
    sent,
    write,
)
from apps.offers.tests.public import opened, token_in, token_of
from core.auth.tests.builders import NOW
from core.domain.lines import BusinessLine
from core.modules.tests.builders import turn
from tests.company import ANNA, as_, boss, customer
from tests.goods import Parameter, pln, product
from tests.work import give_customer, led_by

pytestmark = pytest.mark.django_db
# The whole answer. A new name needs a decision of Krystian (docs/15).
ALLOWED = {
    "": {
        *("number", "version", "has_newer", "is_accepted", "brand", "layout", "basis"),
        *(
            "valid_until",
            "intro",
            "terms",
            "cheaper_way",
            "buyer_name",
            "issuer_name",
            "has_summary",
            "has_how_to_order",
        ),
        *("variants", "company"),
    },
    "variants": {"name", "lines", "net", "vat", "gross", "by_rate"},
    "lines": {
        *("name", "description", "parameters", "unit", "vat_rate", "quantity", "unit_price"),
        *("discount_percent", "value"),
    },
    "parameters": {"name", "value"},
    "by_rate": {"vat_rate", "net", "vat", "gross"},
    "company": {"name", "phone", "email"},
}
SECRETS = ("123.45", "26.55", "17.70", "21.51", "Hurtownia Tajna", "Rabat tajny", "Po południu")


def offer_for(name: str) -> Offer:
    buyer = customer(name, BusinessLine.BUSINESS, person=ANNA, how_to_talk="Po południu")
    case = led_by(boss(), BusinessLine.BUSINESS)
    give_customer(case.pk, buyer.pk)
    known = offer_in(case.pk)
    costs = CostsData(purchase_net=pln("123.45"), supplier="Hurtownia Tajna", note="Rabat tajny")
    camera = product(f"Kamera dla {name}", parameters=(Parameter("Matryca", "4 Mpx"),))
    line = copied(camera.pk, costs=costs)
    write(boss(), known, saying(line))
    mark_sent(as_(boss()), offer_id=known.pk, version=2)
    return known


def names_in(answer: Any, place: str = "") -> Iterator[tuple[str, str]]:
    """Every name of every element, so one odd line does not hide behind the next."""
    for one in answer if isinstance(answer, list) else [answer]:
        if isinstance(one, dict):
            for name, inner in one.items():
                yield place, name
                yield from names_in(inner, name)


def test_answer_holds_only_what_somebody_has_agreed_to_show() -> None:
    answer = opened(token_of(offer_for("Karczma Ćwiczebna")))

    assert set(names_in(answer.json())) == {
        (place, name) for place, names in ALLOWED.items() for name in names
    }
    text = answer.content.decode()
    assert "150.00" in text
    assert not [one for one in (*SECRETS, ANNA.last_name, ANNA.email) if one in text]


def test_token_of_one_customer_opens_nothing_of_another() -> None:
    first, second = offer_for("Karczma Ćwiczebna"), offer_for("Pensjonat Zmyślony")

    one, other = (opened(token_of(known)) for known in (first, second))

    assert "Karczma" in one.content.decode()
    assert "Karczma" not in other.content.decode()
    assert "Pensjonat" not in one.content.decode()


def test_link_made_too_early_opens_nothing() -> None:
    """Whatever makes a link in the future, a customer never reads a draft."""
    draft = approved().versions.get()
    ensure_link(draft, NOW)

    answer = opened(token_in(address_of(draft)))

    assert (answer.status_code, answer.json()["code"]) == (404, "offer_link_unknown")


def test_guessing_finds_nothing_and_soon_has_to_wait() -> None:
    known = sent()
    token = token_of(known)
    guesses = (token[:-1], token.swapcase(), str(known.pk), str(OfferLink.objects.get().pk), "")
    for guess in guesses:
        answer = opened(guess)
        assert (answer.status_code, answer.json()["code"]) == (404, "offer_link_unknown")
        assert answer["Referrer-Policy"] == "no-referrer"

    answers = [opened(f"{one:043}").status_code for one in range(40)]

    assert answers[0] == 404
    assert answers[-1] == 429
    # Neither another address nor somebody with the link pays for it.
    assert opened("z" * 43, address="203.0.113.8").status_code == 404
    assert opened(token).status_code == 200


def test_database_alone_does_not_give_the_token() -> None:
    known = sent()
    token = token_of(known)

    assert len(token) >= 43
    kept = OfferLink.objects.values().get()
    assert token not in str(kept)
    assert token not in repr(OfferLink.objects.get())


def test_person_who_does_not_see_the_customer_gets_no_link_to_their_page() -> None:
    known = offer_for("Karczma Ćwiczebna")
    turn("customers", on=False)

    with pytest.raises(errors.OfferLinkHiddenError):
        make_link(as_(boss()), offer_id=known.pk, number=1)


def test_answer_is_not_kept_nor_indexed_and_does_not_repeat_the_token() -> None:
    token = token_of(sent())

    answer = opened(token)

    assert token not in answer.content.decode() + str(answer.headers)
    assert answer["Cache-Control"] == "no-store"
    assert answer["X-Robots-Tag"] == "noindex, nofollow"
    assert answer["Referrer-Policy"] == "no-referrer"


def test_turning_the_offers_off_closes_every_link() -> None:
    """The only quick way to stop a leak (docs/21 §7)."""
    token = token_of(sent())
    turn("offers", on=False)

    assert opened(token).status_code == 404
